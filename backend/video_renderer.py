import asyncio
import json
import os
import shutil
import subprocess
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

from khmer_utils import generate_ass_subtitles
from tts_engine import synthesize_khmer_tts

BASE_DIR = Path(__file__).resolve().parent.parent
RENDERS_DIR = BASE_DIR / "data" / "renders"
RENDERS_DIR.mkdir(parents=True, exist_ok=True)

RENDER_JOBS: Dict[str, Dict[str, Any]] = {}
_EXECUTOR = ThreadPoolExecutor(max_workers=3)


def _resolve_local_path(url_or_path: str) -> Optional[Path]:
    if not url_or_path:
        return None
    clean = url_or_path.split("?")[0].strip()
    if clean.startswith("/assets/"):
        p = BASE_DIR / clean.lstrip("/")
        return p if p.exists() else None
    if clean.startswith("/data/"):
        p = BASE_DIR / clean.lstrip("/")
        return p if p.exists() else None
    p = Path(clean)
    return p if p.exists() else None


def _build_image_motion_filter(motion: str, width: int, height: int, fps: int, frames: int) -> str:
    """
    Create smooth, jitter-free Ken Burns motion filter for still 3D images.
    Pre-scales image with gentle supersampling to prevent sub-pixel jitter.
    """
    # Scale to cover target frame with 18% headroom for pan/zoom
    cover_w = int(round(width * 1.18))
    cover_h = int(round(height * 1.18))
    # Ensure even dimensions
    cover_w += cover_w % 2
    cover_h += cover_h % 2

    base = f"scale={cover_w}:{cover_h}:force_original_aspect_ratio=increase,crop={cover_w}:{cover_h},setsar=1"
    fmax = max(1, frames - 1)

    if motion == "zoom_out":
        zp = (
            f"zoompan=z='1.14-0.12*(on/{fmax})':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s={width}x{height}:fps={fps}"
        )
    elif motion == "pan_left":
        zp = (
            f"zoompan=z='1.12':"
            f"x='(iw-iw/zoom)*(1-on/{fmax})':y='(ih-ih/zoom)/2':"
            f"d={frames}:s={width}x{height}:fps={fps}"
        )
    elif motion == "pan_right":
        zp = (
            f"zoompan=z='1.12':"
            f"x='(iw-iw/zoom)*(on/{fmax})':y='(ih-ih/zoom)/2':"
            f"d={frames}:s={width}x{height}:fps={fps}"
        )
    elif motion == "static":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,fps={fps}"
        )
    else:  # zoom_in (default cinematic storytelling push-in)
        zp = (
            f"zoompan=z='1.0+0.12*(on/{fmax})':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s={width}x{height}:fps={fps}"
        )

    return f"{base},{zp},format=yuv420p"


def _render_single_scene_clip(
    idx: int,
    scene: Dict[str, Any],
    work_dir: Path,
    width: int,
    height: int,
    fps: int,
    scene_duration: float,
    audio_path: Path,
) -> Path:
    """Render one scene segment (image+Ken Burns OR video/3D clip) with synced Khmer audio."""
    out_clip = work_dir / f"seg_{idx:04d}.mp4"
    frames = max(12, int(round(scene_duration * fps)))

    visual_source = scene.get("visualSource", "image")
    video_path = _resolve_local_path(scene.get("videoUrl", ""))
    image_path = _resolve_local_path(scene.get("imageUrl", ""))

    # Fallback image if missing
    if not video_path and not image_path:
        image_path = BASE_DIR / "assets" / "scenes" / "scene_kitchen.jpg"

    fade_out_start = max(0.0, scene_duration - 0.28)
    fade_vf = f"fade=t=in:st=0:d=0.25,fade=t=out:st={fade_out_start:.3f}:d=0.25"

    if visual_source in ("video", "3d_clip") and video_path and video_path.exists():
        vf = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,fps={fps},{fade_vf},format=yuv420p"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(video_path),
            "-i",
            str(audio_path),
            "-t",
            f"{scene_duration:.3f}",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "21",
            "-c:a",
            "aac",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-b:a",
            "160k",
            "-af",
            f"apad=whole_dur={scene_duration:.3f}",
            "-shortest",
            str(out_clip),
        ]
    else:
        motion = scene.get("motion", "zoom_in")
        # For very long scenes (>18s), keep Ken Burns smooth and responsive
        vf = _build_image_motion_filter(motion, width, height, fps, frames) + f",{fade_vf}"
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(image_path),
            "-i",
            str(audio_path),
            "-t",
            f"{scene_duration:.3f}",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-b:a",
            "160k",
            "-af",
            f"apad=whole_dur={scene_duration:.3f}",
            str(out_clip),
        ]

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg scene {idx + 1} error: {res.stderr[-400:]}")
    return out_clip


def _run_ffmpeg_pipeline(
    job_id: str,
    prepared_scenes: List[Dict[str, Any]],
    options: Dict[str, Any],
) -> None:
    job = RENDER_JOBS[job_id]
    work_dir = RENDERS_DIR / f"work_{job_id}"
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        aspect = options.get("aspectRatio", "9:16")
        quality = options.get("quality", "720p")
        fps = int(options.get("fps", 25))
        if aspect == "16:9":
            width, height = (1920, 1080) if quality == "1080p" else (1280, 720)
        else:
            width, height = (1080, 1920) if quality == "1080p" else (720, 1280)

        pause_between = float(options.get("scenePause", 0.25))
        total_scenes = len(prepared_scenes)

        # Step 2: Render individual scene clips
        job["stage"] = "rendering_scenes"
        job["message"] = f"កំពុង Render ឈុតវីដេអូ 3D ទាំង {total_scenes} ឈុត..."
        job["progress"] = 22

        timeline_scenes: List[Dict[str, Any]] = []
        cursor = 0.0
        clip_paths: List[Path] = []

        for idx, sc in enumerate(prepared_scenes):
            sc_dur = round(float(sc["duration"]) + pause_between, 3)
            clip = _render_single_scene_clip(
                idx=idx,
                scene=sc,
                work_dir=work_dir,
                width=width,
                height=height,
                fps=fps,
                scene_duration=sc_dur,
                audio_path=Path(sc["audioFile"]),
            )
            clip_paths.append(clip)
            timeline_scenes.append(
                {
                    "timeline_start": round(cursor, 3),
                    "timeline_end": round(cursor + sc_dur, 3),
                    "timings": sc.get("timings", []),
                }
            )
            cursor += sc_dur
            job["progress"] = 22 + int(((idx + 1) / max(1, total_scenes)) * 48)
            job["message"] = f"បាន Render ឈុតទី {idx + 1}/{total_scenes} ({cursor:.1f} វិនាទី)..."

        # Step 3: Concatenate scene clips cleanly
        job["stage"] = "concatenating"
        job["message"] = "កំពុងភ្ជាប់ឈុតវីដេអូ និងសំឡេងនិទានខ្មែរ..."
        job["progress"] = 74

        concat_list = work_dir / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in clip_paths) + "\n",
            encoding="utf-8",
        )
        merged_mp4 = work_dir / "merged.mp4"
        res_concat = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c",
                "copy",
                str(merged_mp4),
            ],
            capture_output=True,
            text=True,
        )
        if res_concat.returncode != 0:
            raise RuntimeError(f"FFmpeg concat error: {res_concat.stderr[-400:]}")

        # Step 4: Generate Khmer Karaoke ASS subtitles & Burn-in + BGM Mix
        job["stage"] = "subtitles_and_mix"
        job["message"] = "កំពុងដាក់អក្សរខ្មែររត់ពណ៌លឿង (Karaoke) និងភ្លេងផ្ទៃខាងក្រោយ..."
        job["progress"] = 84

        ass_content = generate_ass_subtitles(
            timeline_scenes=timeline_scenes,
            width=width,
            height=height,
            subtitle_style=options.get("subtitleStyle"),
            watermark_text=options.get("watermark", ""),
        )
        ass_path = work_dir / "khmer_karaoke.ass"
        ass_path.write_text(ass_content, encoding="utf-8")

        final_filename = f"khmer_story_{job_id}.mp4"
        final_mp4 = RENDERS_DIR / final_filename

        # Escape ASS path for FFmpeg filtergraph
        ass_escaped = ass_path.as_posix().replace("\\", "/").replace(":", "\\:")
        bgm_path = _resolve_local_path(options.get("bgm", ""))
        bgm_vol = max(0.0, min(0.6, float(options.get("bgmVolume", 0.15))))

        if bgm_path and bgm_path.exists() and bgm_vol > 0.005:
            cmd_final = [
                "ffmpeg",
                "-y",
                "-i",
                str(merged_mp4),
                "-stream_loop",
                "-1",
                "-i",
                str(bgm_path),
                "-filter_complex",
                (
                    f"[0:v]ass='{ass_escaped}'[vout];"
                    f"[1:a]volume={bgm_vol:.3f}[bgm];"
                    f"[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2,dynaudnorm=f=150:g=15[aout]"
                ),
                "-map",
                "[vout]",
                "-map",
                "[aout]",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(final_mp4),
            ]
        else:
            cmd_final = [
                "ffmpeg",
                "-y",
                "-i",
                str(merged_mp4),
                "-vf",
                f"ass='{ass_escaped}'",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(final_mp4),
            ]

        res_final = subprocess.run(cmd_final, capture_output=True, text=True)
        if res_final.returncode != 0:
            raise RuntimeError(f"FFmpeg final burn-in error: {res_final.stderr[-500:]}")

        size_mb = round(final_mp4.stat().st_size / (1024 * 1024), 2)
        job.update(
            {
                "status": "completed",
                "stage": "done",
                "progress": 100,
                "message": f"ផលិតវីដេអូ MP4 រួចរាល់! ({cursor:.1f} វិនាទី • {size_mb} MB)",
                "videoUrl": f"/data/renders/{final_filename}",
                "downloadUrl": f"/api/render/{job_id}/download",
                "duration": round(cursor, 2),
                "sizeMb": size_mb,
                "width": width,
                "height": height,
                "completedAt": time.time(),
            }
        )
    except Exception as exc:
        job.update(
            {
                "status": "failed",
                "stage": "error",
                "message": f"មានបញ្ហាក្នុងការផលិតវីដេអូ៖ {exc}",
                "error": str(exc),
            }
        )
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


async def start_render_job(scenes: List[Dict[str, Any]], options: Dict[str, Any]) -> Dict[str, Any]:
    """Kick off an async full MP4 render job (supports 10-15 min multi-scene videos)."""
    if not scenes:
        raise ValueError("សូមបន្ថែមយ៉ាងតិច ១ ឈុតជាមុនសិន។")

    job_id = uuid.uuid4().hex[:10]
    RENDER_JOBS[job_id] = {
        "jobId": job_id,
        "status": "running",
        "stage": "tts",
        "progress": 5,
        "message": "កំពុងរៀបចំសំឡេងនិយាយភាសាខ្មែរ (Khmer TTS)...",
        "createdAt": time.time(),
    }

    async def _driver() -> None:
        try:
            # Step 1: Ensure every scene has generated Khmer TTS audio & word timings
            sem = asyncio.Semaphore(5)
            prepared: List[Dict[str, Any]] = [None] * len(scenes)  # type: ignore

            async def _prep(i: int, sc: Dict[str, Any]) -> None:
                async with sem:
                    narration = (sc.get("narration") or "").strip() or "សួស្ដី។"
                    tts_res = await synthesize_khmer_tts(
                        text=narration,
                        voice=sc.get("voice", "km-KH-SreymomNeural"),
                        rate=sc.get("rate", "+0%"),
                        pitch=sc.get("pitch", "+0Hz"),
                    )
                    merged = dict(sc)
                    merged["audioUrl"] = tts_res["audioUrl"]
                    merged["audioFile"] = tts_res["audioFile"]
                    merged["duration"] = tts_res["duration"]
                    merged["timings"] = tts_res["timings"]
                    prepared[i] = merged

            await asyncio.gather(*[_prep(i, sc) for i, sc in enumerate(scenes)])
            RENDER_JOBS[job_id]["progress"] = 20
            RENDER_JOBS[job_id]["message"] = "បង្កើតសំឡេងខ្មែររួចរាល់! កំពុងចាប់ផ្ដើម Render វីដេអូ..."

            loop = asyncio.get_running_loop()
            await loop.run_in_executor(
                _EXECUTOR,
                _run_ffmpeg_pipeline,
                job_id,
                prepared,
                options,
            )
        except Exception as exc:
            RENDER_JOBS[job_id].update(
                {
                    "status": "failed",
                    "stage": "error",
                    "message": f"បរាជ័យក្នុងការផលិតវីដេអូ៖ {exc}",
                    "error": str(exc),
                }
            )

    asyncio.create_task(_driver())
    return RENDER_JOBS[job_id]
