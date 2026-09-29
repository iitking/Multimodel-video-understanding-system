"""Video summarization and highlight retrieval endpoints."""
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.session import get_db
from src.db.repository import VideoRepository
from src.utils.storage import storage_manager

router = APIRouter(prefix="/videos", tags=["summary"])

@router.get("/{video_id}/summary")
async def get_summary(
    video_id: str,
    style: str = Query("detailed", pattern="^(short|detailed|chapters)$"),
    db: AsyncSession = Depends(get_db)
):
    """Returns video summary based on requested style."""
    repo = VideoRepository(db)
    video = await repo.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if style == "short":
        return {
            "video_id": video.id,
            "style": "short",
            "summary": video.summary_short or "No summary generated yet."
        }
    elif style == "chapters":
        chapters = [
            {
                "index": c.chapter_index,
                "t_start": c.t_start,
                "t_end": c.t_end,
                "title": c.title,
                "summary": c.summary,
            }
            for c in video.chapters
        ]
        return {
            "video_id": video.id,
            "style": "chapters",
            "chapters": chapters
        }
    else:
        return {
            "video_id": video.id,
            "style": "detailed",
            "summary": video.summary or "No summary generated yet."
        }

@router.get("/{video_id}/highlights")
async def get_highlights(video_id: str, db: AsyncSession = Depends(get_db)):
    """Returns auto-detected key moments and playable clips."""
    repo = VideoRepository(db)
    video = await repo.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    highlights = await repo.get_highlights_by_video(video_id)
    results = []
    for h in highlights:
        clip_url = None
        if h.clip_path:
            rel = str(h.clip_path).replace(str(storage_manager.base_dir), "").lstrip("/")
            clip_url = f"/media/{rel}"

        results.append({
            "id": h.id,
            "t_start": h.t_start,
            "t_end": h.t_end,
            "score": h.score,
            "reason": h.reason,
            "clip_url": clip_url,
        })

    return {
        "video_id": video_id,
        "count": len(results),
        "highlights": results
    }
