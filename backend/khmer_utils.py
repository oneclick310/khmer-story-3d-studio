import json
import re
import subprocess
from typing import Any, Dict, List, Optional


def segment_khmer_words(text: str) -> List[str]:
    """Segment Khmer text into accurate words using Node's ICU Intl.Segmenter('km')."""
    if not text or not text.strip():
        return []
    try:
        js = (
            "const text = process.argv[1];"
            "const seg = new Intl.Segmenter('km', { granularity: 'word' });"
            "const out = [...seg.segment(text)].map(s => s.segment);"
            "process.stdout.write(JSON.stringify(out));"
        )
        res = subprocess.run(
            ["node", "-e", js, text],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        tokens = json.loads(res.stdout)
        return _merge_punctuation_tokens(tokens)
    except Exception:
        # Pure-Python fallback: Khmer orthographic clusters + spaces
        return _fallback_khmer_segment(text)


def _merge_punctuation_tokens(tokens: List[str]) -> List[str]:
    """Attach punctuation marks (like ។ ? ! « ») to adjacent words cleanly."""
    merged: List[str] = []
    leading_punct = {"«", '"', "'", "(", "["}
    trailing_punct = {"»", "។", "៕", "?", "!", ",", ".", ":", ";", ")", "]", "៖", "ៗ"}
    pending_prefix = ""

    for tok in tokens:
        if not tok:
            continue
        if tok.isspace():
            merged.append(" ")
            continue
        if tok in leading_punct:
            pending_prefix += tok
            continue
        if tok in trailing_punct and merged:
            # Attach to the last non-space token
            idx = len(merged) - 1
            while idx >= 0 and merged[idx] == " ":
                idx -= 1
            if idx >= 0:
                merged[idx] += tok
                continue
        merged.append(pending_prefix + tok)
        pending_prefix = ""

    if pending_prefix:
        if merged:
            merged[-1] += pending_prefix
        else:
            merged.append(pending_prefix)
    return merged


def _fallback_khmer_segment(text: str) -> List[str]:
    pattern = re.compile(
        r"\s+|[\u1780-\u17B3](?:\u17D2[\u1780-\u17A2])*[\u17B6-\u17D1\u17D3\u17DD]*|[^\s]"
    )
    return _merge_punctuation_tokens(pattern.findall(text))


def _khmer_weight(word: str) -> float:
    """Estimate spoken duration weight of a Khmer word based on syllable nuclei."""
    clean = re.sub(r"[\s«»\"'().,?!។៕៖]", "", word)
    if not clean:
        return 0.2
    # Count base consonants / independent vowels (excluding subscripts after coeng \u17D2)
    without_subscripts = re.sub(r"\u17D2[\u1780-\u17A2]", "", clean)
    bases = re.findall(r"[\u1780-\u17B3a-zA-Z0-9]", without_subscripts)
    return max(1.0, float(len(bases)))


def build_karaoke_timings(
    text: str,
    word_boundaries: List[Dict[str, Any]],
    total_duration: float,
) -> List[Dict[str, Any]]:
    """
    Build exact word-by-word karaoke timings for Khmer text.
    Uses Edge TTS WordBoundary microsecond spans and subdivides each phrase span
    into authentic Khmer words via ICU Intl.Segmenter.
    """
    total_duration = max(0.3, float(total_duration))
    result: List[Dict[str, Any]] = []

    if word_boundaries:
        for wb in word_boundaries:
            wb_text = (wb.get("text") or "").strip()
            if not wb_text:
                continue
            start_s = float(wb.get("offset", 0)) / 10_000_000.0
            dur_s = max(0.08, float(wb.get("duration", 1_000_000)) / 10_000_000.0)
            end_s = min(total_duration, start_s + dur_s)

            sub_tokens = segment_khmer_words(wb_text)
            spoken_words = [t for t in sub_tokens if t.strip()]
            if not spoken_words:
                continue

            weights = [_khmer_weight(w) for w in spoken_words]
            sum_w = sum(weights) or 1.0
            cursor = start_s
            for idx, (w, weight) in enumerate(zip(spoken_words, weights)):
                w_dur = (end_s - start_s) * (weight / sum_w)
                w_end = end_s if idx == len(spoken_words) - 1 else cursor + w_dur
                result.append(
                    {
                        "word": w,
                        "start": round(cursor, 3),
                        "end": round(max(cursor + 0.04, w_end), 3),
                        "space_after": (idx == len(spoken_words) - 1),
                    }
                )
                cursor = w_end

    if not result:
        # Fallback: proportional distribution across segmented Khmer words
        tokens = segment_khmer_words(text)
        entries = []
        for idx, tok in enumerate(tokens):
            if tok.strip():
                has_space = idx + 1 < len(tokens) and tokens[idx + 1] == " "
                entries.append((tok, has_space))
        if not entries:
            return []
        weights = [_khmer_weight(w) for w, _ in entries]
        sum_w = sum(weights) or 1.0
        lead_in = min(0.12, total_duration * 0.04)
        usable = max(0.2, total_duration - lead_in - 0.08)
        cursor = lead_in
        for idx, ((w, has_space), weight) in enumerate(zip(entries, weights)):
            w_dur = usable * (weight / sum_w)
            w_end = (lead_in + usable) if idx == len(entries) - 1 else cursor + w_dur
            result.append(
                {
                    "word": w,
                    "start": round(cursor, 3),
                    "end": round(max(cursor + 0.04, w_end), 3),
                    "space_after": has_space,
                }
            )
            cursor = w_end

    # Ensure monotonic non-overlapping continuity
    for i in range(len(result)):
        if i > 0 and result[i]["start"] < result[i - 1]["end"]:
            result[i]["start"] = result[i - 1]["end"]
        if result[i]["end"] <= result[i]["start"]:
            result[i]["end"] = round(result[i]["start"] + 0.05, 3)

    return result


def chunk_timings_into_lines(
    timings: List[Dict[str, Any]],
    max_chars: int = 34,
) -> List[List[Dict[str, Any]]]:
    """Group word timings into clean subtitle lines matching KC Talk visual rhythm."""
    if not timings:
        return []
    chunks: List[List[Dict[str, Any]]] = []
    current: List[Dict[str, Any]] = []
    curr_len = 0

    for item in timings:
        w = item["word"]
        w_len = len(w) + (1 if item.get("space_after") else 0)
        ends_sentence = any(w.endswith(p) for p in ("។", "?", "!", "»", "៖"))
        if current and (curr_len + w_len > max_chars):
            chunks.append(current)
            current = [item]
            curr_len = w_len
        else:
            current.append(item)
            curr_len += w_len
        if ends_sentence and curr_len >= max_chars * 0.52:
            chunks.append(current)
            current = []
            curr_len = 0

    if current:
        chunks.append(current)
    return chunks


def _fmt_ass_time(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hrs}:{mins:02d}:{secs:05.2f}"


def _hex_to_ass_bgr(hex_color: str) -> str:
    """Convert #RRGGBB to ASS &H00BBGGRR& format."""
    c = (hex_color or "#FFD426").strip().lstrip("#")
    if len(c) != 6:
        c = "FFD426"
    r, g, b = c[0:2], c[2:4], c[4:6]
    return f"&H00{b.upper()}{g.upper()}{r.upper()}&"


def _escape_ass(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def generate_ass_subtitles(
    timeline_scenes: List[Dict[str, Any]],
    width: int,
    height: int,
    subtitle_style: Optional[Dict[str, Any]] = None,
    watermark_text: str = "",
) -> str:
    """
    Generate ASS subtitles with authentic KC-Talk word-by-word yellow karaoke highlight
    and optional channel watermark.
    """
    style = subtitle_style or {}
    is_vertical = height > width
    base_font_size = int(style.get("fontSize", 48 if is_vertical else 54))
    scale_factor = width / (720.0 if is_vertical else 1280.0)
    font_size = max(24, int(round(base_font_size * scale_factor)))
    outline = round(float(style.get("outline", 4.5)) * scale_factor, 1)
    shadow = round(float(style.get("shadow", 2.0)) * scale_factor, 1)
    margin_v_pct = float(style.get("marginBottomPct", 22 if is_vertical else 10))
    margin_v = int(height * (margin_v_pct / 100.0))
    margin_lr = int(width * 0.06)

    primary_ass = _hex_to_ass_bgr(style.get("textColor", "#FFFFFF"))
    highlight_ass = _hex_to_ass_bgr(style.get("highlightColor", "#FFD426"))
    outline_ass = _hex_to_ass_bgr(style.get("outlineColor", "#000000"))
    font_name = style.get("fontFamily", "Noto Sans Khmer")
    max_chars = 32 if is_vertical else 52

    wm_size = max(20, int(round(26 * scale_factor)))
    wm_margin_l = int(width * 0.06)
    wm_margin_v = int(height * (0.24 if is_vertical else 0.05))

    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: KhmerKaraoke,{font_name},{font_size},{primary_ass},{highlight_ass},{outline_ass},&H70000000,-1,0,0,0,100,100,0,0,1,{outline},{shadow},2,{margin_lr},{margin_lr},{margin_v},1",
        f"Style: Watermark,{font_name},{wm_size},&H68FFFFFF,&H68FFFFFF,&H80000000,&H00000000,-1,0,0,0,100,100,0,0,1,1.5,1,7,{wm_margin_l},{wm_margin_l},{wm_margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    total_end = 0.0
    for sc in timeline_scenes:
        sc_start = float(sc["timeline_start"])
        sc_end = float(sc["timeline_end"])
        total_end = max(total_end, sc_end)
        timings = sc.get("timings") or []
        if not timings:
            continue

        chunks = chunk_timings_into_lines(timings, max_chars=max_chars)
        for c_idx, chunk in enumerate(chunks):
            chunk_end = chunk[-1]["end"]
            # Stretch last word of chunk gently to next chunk start (up to 0.35s) to prevent flicker
            if c_idx + 1 < len(chunks):
                next_start = chunks[c_idx + 1][0]["start"]
                if next_start - chunk_end <= 0.35:
                    chunk_end = next_start

            for w_idx, active_w in enumerate(chunk):
                ev_start = sc_start + float(active_w["start"])
                if w_idx + 1 < len(chunk):
                    ev_end = sc_start + float(chunk[w_idx + 1]["start"])
                else:
                    ev_end = sc_start + float(chunk_end)
                ev_end = min(sc_end, max(ev_start + 0.04, ev_end))

                parts = []
                for idx2, item in enumerate(chunk):
                    escaped = _escape_ass(item["word"])
                    if idx2 == w_idx:
                        parts.append(f"{{\\c{highlight_ass}}}{escaped}{{\\c{primary_ass}}}")
                    else:
                        parts.append(escaped)
                    if item.get("space_after") and idx2 < len(chunk) - 1:
                        parts.append(" ")
                ass_text = "".join(parts)
                lines.append(
                    f"Dialogue: 1,{_fmt_ass_time(ev_start)},{_fmt_ass_time(ev_end)},KhmerKaraoke,,0,0,0,,{ass_text}"
                )

    if watermark_text and watermark_text.strip() and total_end > 0:
        lines.append(
            f"Dialogue: 0,0:00:00.00,{_fmt_ass_time(total_end)},Watermark,,0,0,0,,{_escape_ass(watermark_text.strip())}"
        )

    return "\n".join(lines) + "\n"


def split_khmer_story_into_scenes(
    script: str,
    target_minutes: int = 10,
    default_mode: str = "hybrid",
) -> List[Dict[str, Any]]:
    """
    Split a Khmer story script (short or 10-15 minute long-form) into structured scenes
    with automatic speaker detection, camera shots, mood, and character evolution stages.
    """
    raw = (script or "").strip()
    if not raw:
        return []

    # Split by paragraphs and sentence boundaries (។ ? ! newlines)
    paragraphs = [p.strip() for p in re.split(r"\n+", raw) if p.strip()]
    sentences: List[str] = []
    for p in paragraphs:
        parts = re.split(r"(?<=[។?!»])\s*", p)
        for part in parts:
            part = part.strip()
            if part:
                sentences.append(part)

    # Group sentences into scenes of ~120-210 chars (~9-15 seconds of Khmer speech)
    grouped: List[str] = []
    buf = ""
    for s in sentences:
        if buf and len(buf) + len(s) > 175:
            grouped.append(buf.strip())
            buf = s
        else:
            buf = f"{buf} {s}".strip() if buf else s
    if buf:
        grouped.append(buf.strip())

    camera_cycle = [
        ("over_shoulder", "scene_kitchen.jpg", "zoom_in"),
        ("mother_medium", "scene_mother.jpg", "pan_right"),
        ("boy_closeup", "scene_boy.jpg", "zoom_in"),
        ("mother_stirring", "scene_kitchen.jpg", "zoom_out"),
        ("dinner_table", "scene_dinner.jpg", "pan_left"),
        ("evolved_sunset", "scene_evolved.jpg", "zoom_out"),
    ]

    total = len(grouped)
    scenes: List[Dict[str, Any]] = []
    for i, text in enumerate(grouped):
        progress = i / max(1, total - 1)
        # Determine character appearance evolution stage across story arc
        if progress < 0.35:
            evo_stage = "childhood"
            evo_label = "ដំណាក់កាលទី១៖ វ័យកុមារភាព"
            lighting = "morning_warm"
        elif progress < 0.72:
            evo_stage = "youth"
            evo_label = "ដំណាក់កាលទី២៖ វ័យលូតលាស់ និងការតស៊ូ"
            lighting = "evening_lamp"
        else:
            evo_stage = "adult"
            evo_label = "ដំណាក់កាលទី៣៖ វ័យពេញវ័យ និងការវិវត្តន៍"
            lighting = "sunset_gold"

        # Detect speaker & voice
        voice = "km-KH-SreymomNeural"
        speaker = "អ្នកនិទាន (ស្រី)"
        emotion = "gentle"
        if any(k in text for k in ("ពុក", "ឪពុក", "បុរស", "កូនប្រុស៖")):
            voice = "km-KH-PisethNeural"
            speaker = "សំឡេងប្រុស (ពិសិដ្ឋ)"
        if any(k in text for k in ("សោកសៅ", "យំ", "បាត់បង់", "ទឹកភ្នែក", "មិនដេក")):
            emotion = "sad"
        elif any(k in text for k in ("ញញឹម", "សប្បាយ", "ជោគជ័យ", "សុភមង្គល")):
            emotion = "happy"
        elif any(k in text for k in ("សួរ", "ឬ?", "ម៉ែស្ងាត់")):
            emotion = "worried"

        # Smart scene visual selection
        if "ញ៉ាំបាយ" in text or "តុបាយ" in text or "ចង្កៀង" in text:
            cam, demo_img, motion = ("dinner_table", "scene_dinner.jpg", "zoom_in")
            lighting = "evening_lamp"
        elif evo_stage == "adult" and progress >= 0.78:
            cam, demo_img, motion = ("evolved_sunset", "scene_evolved.jpg", "zoom_out")
            lighting = "sunset_gold"
        elif "កូន" in text and "ម៉ែ" not in text[:12]:
            cam, demo_img, motion = ("boy_closeup", "scene_boy.jpg", "zoom_in")
        elif "ម៉ែ" in text or "ផ្ទះបាយ" in text or "ដាំបាយ" in text:
            cam, demo_img, motion = (
                ("mother_medium", "scene_mother.jpg", "pan_right")
                if i % 2 == 1
                else ("over_shoulder", "scene_kitchen.jpg", "zoom_in")
            )
        else:
            cam, demo_img, motion = camera_cycle[i % len(camera_cycle)]

        visual_source = "3d_stage" if default_mode == "3d_stage" else "image"
        scenes.append(
            {
                "id": f"scene_{i + 1}",
                "title": f"ឈុតទី {i + 1}",
                "narration": text,
                "speaker": speaker,
                "voice": voice,
                "rate": "+0%",
                "pitch": "+0Hz",
                "visualSource": visual_source,
                "imageUrl": f"/assets/scenes/{demo_img}",
                "videoUrl": "",
                "motion": motion,
                "cameraPreset": cam,
                "lighting": lighting,
                "emotion": emotion,
                "evolutionStage": evo_stage,
                "evolutionLabel": evo_label,
                "aiPrompt": (
                    f"Stylized 3D animated Cambodian story film still, {evo_stage} stage, "
                    f"warm wooden Khmer house, {cam} shot, {emotion} emotion, {lighting} lighting, "
                    f"consistent characters, cinematic 3D Pixar-Blender aesthetic, no text."
                ),
                "audioUrl": "",
                "duration": max(4.0, round(len(text) / 14.5, 2)),
                "timings": [],
            }
        )

    return scenes
