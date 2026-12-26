import asyncio
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import edge_tts

from khmer_utils import build_karaoke_timings

BASE_DIR = Path(__file__).resolve().parent.parent
TTS_DIR = BASE_DIR / "data" / "tts"
TTS_DIR.mkdir(parents=True, exist_ok=True)

AVAILABLE_VOICES = [
    {
        "id": "km-KH-SreymomNeural",
        "name": "ស្រីមុំ (Sreymom - សំឡេងស្រីធម្មជាតិ)",
        "gender": "female",
        "locale": "km-KH",
        "badge": "ឥតគិតថ្លៃ • Neural",
    },
    {
        "id": "km-KH-PisethNeural",
        "name": "ពិសិដ្ឋ (Piseth - សំឡេងប្រុសធម្មជាតិ)",
        "gender": "male",
        "locale": "km-KH",
        "badge": "ឥតគិតថ្លៃ • Neural",
    },
]


def _probe_duration(audio_path: Path) -> float:
    try:
        res = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        return max(0.3, float(res.stdout.strip()))
    except Exception:
        return 3.0


def _sanitize_rate(rate: str) -> str:
    r = (rate or "+0%").strip()
    if not r.endswith("%"):
        r = "+0%"
    if not (r.startswith("+") or r.startswith("-")):
        r = "+" + r
    return r


def _sanitize_pitch(pitch: str) -> str:
    p = (pitch or "+0Hz").strip()
    if not p.endswith("Hz"):
        p = "+0Hz"
    if not (p.startswith("+") or p.startswith("-")):
        p = "+" + p
    return p


async def synthesize_khmer_tts(
    text: str,
    voice: str = "km-KH-SreymomNeural",
    rate: str = "+0%",
    pitch: str = "+0Hz",
) -> Dict[str, Any]:
    """Generate cached Khmer neural TTS audio + exact word-by-word karaoke timings."""
    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("អត្ថបទនិទានមិនអាចទទេបានទេ។")

    valid_ids = {v["id"] for v in AVAILABLE_VOICES}
    voice_id = voice if voice in valid_ids else "km-KH-SreymomNeural"
    safe_rate = _sanitize_rate(rate)
    safe_pitch = _sanitize_pitch(pitch)

    cache_key = hashlib.sha256(
        f"{clean_text}|{voice_id}|{safe_rate}|{safe_pitch}|v2".encode("utf-8")
    ).hexdigest()[:20]
    mp3_path = TTS_DIR / f"tts_{cache_key}.mp3"
    meta_path = TTS_DIR / f"tts_{cache_key}.json"

    if mp3_path.exists() and meta_path.exists() and mp3_path.stat().st_size > 200:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return meta

    comm = edge_tts.Communicate(
        clean_text,
        voice=voice_id,
        rate=safe_rate,
        pitch=safe_pitch,
        boundary="WordBoundary",
    )

    word_boundaries: List[Dict[str, Any]] = []
    audio_chunks = bytearray()

    async for chunk in comm.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_chunks.extend(chunk["data"])
        elif ctype == "WordBoundary":
            word_boundaries.append(
                {
                    "offset": chunk.get("offset", 0),
                    "duration": chunk.get("duration", 0),
                    "text": chunk.get("text", ""),
                }
            )

    if len(audio_chunks) < 100:
        raise RuntimeError("មិនអាចបង្កើតសំឡេង Khmer TTS បានទេ សូមសាកល្បងម្តងទៀត។")

    mp3_path.write_bytes(bytes(audio_chunks))
    duration = _probe_duration(mp3_path)
    timings = build_karaoke_timings(clean_text, word_boundaries, duration)

    meta = {
        "audioUrl": f"/data/tts/{mp3_path.name}",
        "audioFile": str(mp3_path),
        "duration": round(duration, 3),
        "voice": voice_id,
        "timings": timings,
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return meta


async def synthesize_batch_tts(scenes: List[Dict[str, Any]], max_concurrent: int = 5) -> List[Dict[str, Any]]:
    """Synthesize Khmer TTS for up to 120 scenes concurrently (supports 10-15 min videos)."""
    sem = asyncio.Semaphore(max_concurrent)

    async def _one(scene: Dict[str, Any]) -> Dict[str, Any]:
        async with sem:
            narration = (scene.get("narration") or "").strip()
            if not narration:
                return {"id": scene.get("id"), "skipped": True}
            res = await synthesize_khmer_tts(
                text=narration,
                voice=scene.get("voice", "km-KH-SreymomNeural"),
                rate=scene.get("rate", "+0%"),
                pitch=scene.get("pitch", "+0Hz"),
            )
            return {
                "id": scene.get("id"),
                "audioUrl": res["audioUrl"],
                "duration": res["duration"],
                "timings": res["timings"],
            }

    return await asyncio.gather(*[_one(sc) for sc in scenes])
