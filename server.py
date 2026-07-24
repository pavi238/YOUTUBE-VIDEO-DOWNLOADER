import os
import sys
import uuid
import json
import asyncio
import threading
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from sse_starlette.sse import EventSourceResponse

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.downloader import YouTubeDownloader
from core.history import HistoryManager
from core.utils import is_valid_youtube_url, get_default_download_dir, format_bytes, check_ffmpeg_installed

app = FastAPI(
    title="YouTube Video & Audio Downloader API",
    description="Full-stack asynchronous YouTube downloader API with real-time streaming progress.",
    version="2.0.0"
)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

downloader = YouTubeDownloader()
history_mgr = HistoryManager()

# Job storage for live tracking
jobs: Dict[str, Dict[str, Any]] = {}

class ParseRequest(BaseModel):
    url: str

class DownloadRequest(BaseModel):
    url: str
    quality: str = "Best Quality"
    output_folder: Optional[str] = None

@app.post("/api/parse")
async def parse_video_info(req: ParseRequest):
    """Parses YouTube metadata for a given URL without downloading."""
    url = req.url.strip()
    if not is_valid_youtube_url(url):
        raise HTTPException(status_code=400, detail="Invalid YouTube URL provided.")

    loop = asyncio.get_running_loop()
    try:
        info = await loop.run_in_executor(None, downloader.fetch_info, url)
        info["has_ffmpeg"] = check_ffmpeg_installed()
        return info
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch metadata: {str(e)}")

@app.post("/api/download")
async def start_download(req: DownloadRequest, background_tasks: BackgroundTasks):
    """Enqueues a video or audio download job and returns a unique job_id."""
    url = req.url.strip()
    if not is_valid_youtube_url(url):
        raise HTTPException(status_code=400, detail="Invalid YouTube URL.")

    job_id = str(uuid.uuid4())
    output_dir = req.output_folder or get_default_download_dir()
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    job_data = {
        "job_id": job_id,
        "url": url,
        "quality": req.quality,
        "status": "downloading",
        "percentage": 0.0,
        "speed_str": "0 B/s",
        "eta_str": "00:00",
        "downloaded_str": "0 B",
        "total_str": "0 B",
        "filename": "",
        "filepath": None,
        "error": None,
    }
    jobs[job_id] = job_data

    def progress_callback(data):
        job_data.update(data)
        job_data["status"] = data.get("status", "downloading")

    def completion_callback(success: bool, message: str, filepath: Optional[str]):
        if success and filepath and os.path.exists(filepath):
            job_data["status"] = "completed"
            job_data["filepath"] = filepath
            job_data["percentage"] = 100.0
            job_data["downloaded_str"] = format_bytes(os.path.getsize(filepath))
            job_data["total_str"] = job_data["downloaded_str"]
            job_data["speed_str"] = "Done"
            job_data["eta_str"] = "00:00"
            # Save history entry
            history_mgr.add_entry(
                title=os.path.basename(filepath),
                url=url,
                filepath=filepath,
                filesize=format_bytes(os.path.getsize(filepath)),
                quality=req.quality
            )
        else:
            job_data["status"] = "failed"
            job_data["error"] = message

    def run_job():
        try:
            downloader.download(
                url=url,
                output_path=output_dir,
                quality=req.quality,
                progress_callback=progress_callback,
                completion_callback=completion_callback
            )
        except Exception as e:
            job_data["status"] = "failed"
            job_data["error"] = str(e)

    background_tasks.add_task(run_job)
    return {"job_id": job_id, "status": "downloading"}

@app.get("/api/job/{job_id}")
async def get_job_status(job_id: str):
    """Returns current status and live metrics for a specific download job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs[job_id]

@app.get("/api/stream/{job_id}")
async def stream_job_progress(job_id: str, request: Request):
    """Server-Sent Events (SSE) endpoint to stream real-time download status to frontend."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator():
        while True:
            if await request.is_disconnected():
                break

            job_data = jobs.get(job_id, {})
            yield {
                "data": json.dumps(job_data)
            }

            status = job_data.get("status")
            if status in ["completed", "failed", "cancelled"]:
                break

            await asyncio.sleep(0.3)

    return EventSourceResponse(event_generator())

@app.get("/api/file/{job_id}")
async def download_file(job_id: str):
    """Allows browser to trigger file download directly once job completes."""
    job = jobs.get(job_id)
    if not job or job.get("status") != "completed":
        raise HTTPException(status_code=404, detail="File not ready or job not found")

    filepath = job.get("filepath")
    if not filepath or not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File missing on server")

    filename = os.path.basename(filepath)
    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="application/octet-stream"
    )

@app.get("/api/history")
async def get_history():
    """Returns download history records."""
    return history_mgr.load_history()

@app.delete("/api/history")
async def clear_history():
    """Clears download history."""
    history_mgr.clear_history()
    return {"status": "cleared"}

# Static Files & Frontend SPA Routing
web_dir = os.path.join(os.path.dirname(__file__), "web")
if os.path.exists(web_dir):
    app.mount("/static", StaticFiles(directory=web_dir), name="static")

    @app.get("/")
    async def serve_spa():
        return FileResponse(os.path.join(web_dir, "index.html"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
