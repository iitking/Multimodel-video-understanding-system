"""Video management routes: upload, status, details, transcript, streaming, and deletion."""
import shutil
import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from src.utils.logger import logger
from src.utils.storage import storage_manager
from src.db.session import get_db
from src.db.repository import VideoRepository
from src.ingestion.validators import validate_video_file
from src.ingestion.downloader import download_video
from src.workers.tasks import schedule_video_processing
from src.clips.clipper import video_clipper

router = APIRouter(prefix="/videos", tags=["videos"])

class VideoResponse(BaseModel):
    id: str
    title: str
    filename: str
    duration: float
    fps: float
    width: int
    height: int
    status: str
    progress_pct: int
    current_stage: str
    summary_short: Optional[str] = None
    summary: Optional[str] = None

class VideoStatusResponse(BaseModel):
    video_id: str
    status: str
    stage: str
    progress_pct: int
    error_message: Optional[str] = None

class ClipRequest(BaseModel):
    start_sec: float
    end_sec: float

@router.post("", response_model=VideoResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    url: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """Uploads a video file or ingests from a URL, then starts background processing."""
    video_id = str(uuid.uuid4())
    video_dir = storage_manager.get_video_dir(video_id)
    repo = VideoRepository(db)

    if file and file.filename:
        filename = file.filename
        dest_path = video_dir / filename
        with open(dest_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        v_title = title or Path(filename).stem
    elif url:
        v_title = title or "Web Video Stream"
        filename = f"{video_id}.mp4"
        dest_path = video_dir / filename
        try:
            await download_video(url, dest_path)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to download video: {e}")
    else:
        raise HTTPException(status_code=400, detail="Must provide either a file upload or a video URL.")

    # Validate file
    is_valid, msg = validate_video_file(dest_path)
    if not is_valid:
        if dest_path.exists():
            dest_path.unlink()
        raise HTTPException(status_code=400, detail=msg)

    # Record in database
    video = await repo.create_video(
        title=v_title,
        filename=filename,
        filepath=str(dest_path),
        file_size_bytes=dest_path.stat().st_size,
        video_id=video_id,
    )

    # Launch background processing pipeline
    schedule_video_processing(video_id)

    return VideoResponse(
        id=video.id,
        title=video.title,
        filename=video.filename,
        duration=video.duration,
        fps=video.fps,
        width=video.width,
        height=video.height,
        status=video.status,
        progress_pct=video.progress_pct,
        current_stage=video.current_stage,
    )

@router.get("", response_model=List[VideoResponse])
async def list_videos(db: AsyncSession = Depends(get_db)):
    """Lists all uploaded videos and their status."""
    repo = VideoRepository(db)
    videos = await repo.list_videos()
    return [
        VideoResponse(
            id=v.id,
            title=v.title,
            filename=v.filename,
            duration=v.duration,
            fps=v.fps,
            width=v.width,
            height=v.height,
            status=v.status,
            progress_pct=v.progress_pct,
            current_stage=v.current_stage,
            summary_short=v.summary_short,
            summary=v.summary,
        )
        for v in videos
    ]

@router.get("/{video_id}/status", response_model=VideoStatusResponse)
async def get_video_status(video_id: str, db: AsyncSession = Depends(get_db)):
    """Returns stage-wise processing progress."""
    repo = VideoRepository(db)
    video = await repo.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return VideoStatusResponse(
        video_id=video.id,
        status=video.status,
        stage=video.current_stage,
        progress_pct=video.progress_pct,
        error_message=video.error_message,
    )

@router.get("/{video_id}")
async def get_video_details(video_id: str, db: AsyncSession = Depends(get_db)):
    """Returns video metadata, chapters, and summary."""
    repo = VideoRepository(db)
    video = await repo.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    chapters = [
        {
            "id": c.id,
            "index": c.chapter_index,
            "t_start": c.t_start,
            "t_end": c.t_end,
            "title": c.title,
            "summary": c.summary,
            "thumbnail": c.thumbnail,
        }
        for c in video.chapters
    ]

    return {
        "id": video.id,
        "title": video.title,
        "filename": video.filename,
        "duration": video.duration,
        "fps": video.fps,
        "width": video.width,
        "height": video.height,
        "status": video.status,
        "progress_pct": video.progress_pct,
        "current_stage": video.current_stage,
        "summary": video.summary,
        "summary_short": video.summary_short,
        "chapters": chapters,
        "created_at": video.created_at.isoformat() if video.created_at else None,
    }

@router.get("/{video_id}/transcript")
async def get_video_transcript(video_id: str, db: AsyncSession = Depends(get_db)):
    """Returns the time-aligned speaker transcript."""
    repo = VideoRepository(db)
    moments = await repo.get_moments_by_video(video_id)
    if not moments:
        return {"video_id": video_id, "segments": []}

    segments = []
    for m in moments:
        if m.transcript:
            segments.append({
                "moment_id": m.id,
                "t_start": m.t_start,
                "t_end": m.t_end,
                "text": m.transcript,
                "speakers": m.speakers or ["SPEAKER_00"],
            })
    return {"video_id": video_id, "segments": segments}

@router.get("/{video_id}/stream")
async def stream_video(video_id: str, db: AsyncSession = Depends(get_db)):
    """Direct video stream endpoint."""
    repo = VideoRepository(db)
    video = await repo.get_video(video_id)
    if not video or not Path(video.filepath).exists():
        raise HTTPException(status_code=404, detail="Video file not found")
    return FileResponse(video.filepath, media_type="video/mp4")

@router.post("/{video_id}/clip")
async def create_clip(video_id: str, req: ClipRequest, db: AsyncSession = Depends(get_db)):
    """Extracts a custom video clip from start_sec to end_sec."""
    repo = VideoRepository(db)
    video = await repo.get_video(video_id)
    if not video or not Path(video.filepath).exists():
        raise HTTPException(status_code=404, detail="Video file not found")

    clip_file = video_clipper.create_custom_clip(Path(video.filepath), video_id, req.start_sec, req.end_sec)
    return {
        "video_id": video_id,
        "start_sec": req.start_sec,
        "end_sec": req.end_sec,
        "clip_url": f"/media/{clip_file.relative_to(storage_manager.base_dir)}",
    }

@router.delete("/{video_id}")
async def delete_video(video_id: str, db: AsyncSession = Depends(get_db)):
    """Deletes video, files, and vector embeddings."""
    repo = VideoRepository(db)
    from src.indexing.vector_store import vector_store
    vector_store.delete_video_points(video_id)
    storage_manager.cleanup_video(video_id)
    deleted = await repo.delete_video(video_id)
    return {"success": deleted, "video_id": video_id}
