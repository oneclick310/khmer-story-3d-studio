import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure backend directory is on import path
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ai_generator import (
    DEFAULT_CHARACTER_BIBLE,
    DEMO_STORY_SHORT,
    build_long_story_template,
    generate_khmer_story_with_gemini,
    generate_scene_image_with_ai,
)
from khmer_utils import split_khmer_story_into_scenes
from tts_engine import AVAILABLE_VOICES, synthesize_batch_tts, synthesize_khmer_tts
from video_renderer import RENDER_JOBS, RENDERS_DIR, start_render_job

BASE_DIR = BACKEND_DIR.parent
FRONTEND_DIR = BASE_DIR / "frontend"
ASSETS_DIR = BASE_DIR / "assets"
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
PROJECTS_DIR = DATA_DIR / "projects"
THREE_DIR = BASE_DIR / "node_modules" / "three" / "build"

for d in (UPLOADS_DIR, PROJECTS_DIR, RENDERS_DIR, DATA_DIR / "tts"):
    d.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="KhmerStory 3D Video Studio", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class TTSRequest(BaseModel):
    text: str
    voice: str = "km-KH-SreymomNeural"
    rate: str = "+0%"
    pitch: str = "+0Hz"


class BatchTTSRequest(BaseModel):
    scenes: List[Dict[str, Any]]


class StorySplitRequest(BaseModel):
    script: str
    targetMinutes: int = 10
    defaultMode: str = "hybrid"


class AIStoryRequest(BaseModel):
    apiKey: str
    topic: str
    targetMinutes: int = 10
    style: str = "រឿងនិទានគ្រួសារជនបទខ្មែរ 3D បែប KC Talk"
    aspectRatio: str = "9:16"


class AIImageRequest(BaseModel):
    apiKey: str
    prompt: str
    characterBible: str = ""
    evolutionStage: str = "childhood"
    aspectRatio: str = "9:16"


class RenderRequest(BaseModel):
    scenes: List[Dict[str, Any]]
    options: Dict[str, Any] = {}


class SaveProjectRequest(BaseModel):
    id: Optional[str] = None
    title: str
    data: Dict[str, Any]


@app.get("/api/health")
async def health() -> Dict[str, Any]:
    return {"status": "ok", "service": "KhmerStory 3D Studio"}


@app.get("/api/presets")
async def get_presets() -> Dict[str, Any]:
    return {
        "voices": AVAILABLE_VOICES,
        "demoScenes": [
            {"id": "kitchen", "label": "ផ្ទះបាយឈើពេលព្រឹក (ម៉ែដាំបបរ)", "url": "/assets/scenes/scene_kitchen.jpg"},
            {"id": "mother", "label": "ម៉ែសួរកូន (ប្លង់ជិត)", "url": "/assets/scenes/scene_mother.jpg"},
            {"id": "boy", "label": "កូនប្រុសឱនមុខសោកសៅ (វ័យកុមារ)", "url": "/assets/scenes/scene_boy.jpg"},
            {"id": "dinner", "label": "បាយល្ងាចក្រោមពន្លឺចង្កៀងប្រេងកាត", "url": "/assets/scenes/scene_dinner.jpg"},
            {"id": "evolved", "label": "ការវិវត្តន៍ ១៤ ឆ្នាំក្រោយ (ថ្ងៃរៀបលិច)", "url": "/assets/scenes/scene_evolved.jpg"},
        ],
        "bgmTracks": [
            {"id": "none", "label": "គ្មានភ្លេងផ្ទៃខាងក្រោយ", "url": ""},
            {"id": "warm_village", "label": "ភ្លេងភូមិកំណើតកក់ក្ដៅ (Warm Village)", "url": "/assets/audio/warm_village.mp3"},
            {"id": "emotional_memory", "label": "ភ្លេងមនោសញ្ចេតនា (Emotional Memory)", "url": "/assets/audio/emotional_memory.mp3"},
        ],
        "characterBible": DEFAULT_CHARACTER_BIBLE,
        "demoStory": DEMO_STORY_SHORT,
    }


@app.get("/api/templates/{minutes}")
async def get_long_template(minutes: int) -> Dict[str, Any]:
    if minutes <= 2:
        return DEMO_STORY_SHORT
    return build_long_story_template(target_minutes=max(3, min(15, minutes)))


@app.post("/api/tts/generate")
async def api_tts_generate(req: TTSRequest) -> Dict[str, Any]:
    try:
        return await synthesize_khmer_tts(
            text=req.text,
            voice=req.voice,
            rate=req.rate,
            pitch=req.pitch,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/tts/batch")
async def api_tts_batch(req: BatchTTSRequest) -> Dict[str, Any]:
    try:
        results = await synthesize_batch_tts(req.scenes)
        return {"results": results}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/story/split")
async def api_story_split(req: StorySplitRequest) -> Dict[str, Any]:
    scenes = split_khmer_story_into_scenes(
        script=req.script,
        target_minutes=req.targetMinutes,
        default_mode=req.defaultMode,
    )
    return {"scenes": scenes, "count": len(scenes)}


@app.post("/api/ai/story")
async def api_ai_story(req: AIStoryRequest) -> Dict[str, Any]:
    try:
        return await generate_khmer_story_with_gemini(
            api_key=req.apiKey,
            topic=req.topic,
            target_minutes=req.targetMinutes,
            style=req.style,
            aspect_ratio=req.aspectRatio,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/ai/image")
async def api_ai_image(req: AIImageRequest) -> Dict[str, Any]:
    try:
        url = await generate_scene_image_with_ai(
            api_key=req.apiKey,
            prompt=req.prompt,
            character_bible=req.characterBible,
            evolution_stage=req.evolutionStage,
            aspect_ratio=req.aspectRatio,
        )
        return {"imageUrl": url}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/upload")
async def api_upload(file: UploadFile = File(...)) -> Dict[str, Any]:
    ext = Path(file.filename or "upload.bin").suffix.lower() or ".bin"
    allowed = {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm", ".mov", ".mp3", ".wav", ".m4a"}
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"ប្រភេទឯកសារ {ext} មិនត្រូវបានគាំទ្រទេ។")
    name = f"up_{uuid.uuid4().hex[:12]}{ext}"
    dest = UPLOADS_DIR / name
    content = await file.read()
    dest.write_bytes(content)
    kind = "video" if ext in (".mp4", ".webm", ".mov") else ("audio" if ext in (".mp3", ".wav", ".m4a") else "image")
    return {"url": f"/data/uploads/{name}", "kind": kind, "size": len(content)}


@app.post("/api/render/start")
async def api_render_start(req: RenderRequest) -> Dict[str, Any]:
    try:
        return await start_render_job(req.scenes, req.options)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/render/{job_id}")
async def api_render_status(job_id: str) -> Dict[str, Any]:
    job = RENDER_JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="រកមិនឃើញការងារ Render នេះទេ។")
    return job


@app.get("/api/render/{job_id}/download")
async def api_render_download(job_id: str):
    path = RENDERS_DIR / f"khmer_story_{job_id}.mp4"
    if not path.exists():
        raise HTTPException(status_code=404, detail="រកមិនឃើញឯកសារវីដេអូ MP4 ទេ។")
    return FileResponse(
        path,
        media_type="video/mp4",
        filename=f"KhmerStory3D_{job_id}.mp4",
    )


@app.post("/api/projects/save")
async def api_save_project(req: SaveProjectRequest) -> Dict[str, Any]:
    pid = req.id or uuid.uuid4().hex[:10]
    payload = {
        "id": pid,
        "title": req.title,
        "updatedAt": int(time.time()),
        "data": req.data,
    }
    (PROJECTS_DIR / f"{pid}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"id": pid, "title": req.title, "updatedAt": payload["updatedAt"]}


@app.get("/api/projects")
async def api_list_projects() -> Dict[str, Any]:
    items = []
    for p in sorted(PROJECTS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            items.append(
                {
                    "id": d.get("id", p.stem),
                    "title": d.get("title", "គម្រោងគ្មានឈ្មោះ"),
                    "updatedAt": d.get("updatedAt", 0),
                    "sceneCount": len(d.get("data", {}).get("scenes", [])),
                }
            )
        except Exception:
            continue
    return {"projects": items}


@app.get("/api/projects/{project_id}")
async def api_get_project(project_id: str) -> Dict[str, Any]:
    p = PROJECTS_DIR / f"{project_id}.json"
    if not p.exists():
        raise HTTPException(status_code=404, detail="រកមិនឃើញគម្រោងទេ។")
    return json.loads(p.read_text(encoding="utf-8"))


# Static mounts
app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")
app.mount("/data", StaticFiles(directory=str(DATA_DIR)), name="data")
if THREE_DIR.exists():
    app.mount("/vendor/three", StaticFiles(directory=str(THREE_DIR)), name="three")
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
