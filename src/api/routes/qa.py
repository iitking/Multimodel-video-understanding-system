"""Agentic Video Question Answering endpoint."""
from typing import List, Optional, Any, Dict
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.session import get_db
from src.db.repository import VideoRepository
from src.query.graph import video_qa_graph
from src.utils.storage import storage_manager

router = APIRouter(prefix="/videos", tags=["qa"])

class AskRequest(BaseModel):
    question: str

class Citation(BaseModel):
    moment_id: Optional[str] = None
    t_start: float
    t_end: float
    timestamp_str: str
    type: str
    thumbnail: Optional[str] = None
    transcript: Optional[str] = None
    caption: Optional[str] = None
    ocr: Optional[List[str]] = None

class AskResponse(BaseModel):
    answer: str
    citations: List[Citation]
    confidence: float
    intent: str
    verification: Optional[Dict[str, Any]] = None

@router.post("/{video_id}/ask", response_model=AskResponse)
async def ask_video(video_id: str, req: AskRequest, db: AsyncSession = Depends(get_db)):
    """Answers user queries with precise timestamps, evidence citations, and confidence scores."""
    repo = VideoRepository(db)
    video = await repo.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    result = await video_qa_graph.run(query=req.question, video_id=video_id)

    # Format thumbnail URLs for citations
    citations = []
    for c in result.get("citations", []):
        thumb = c.get("thumbnail")
        thumb_url = None
        if thumb:
            try:
                rel = str(thumb).replace(str(storage_manager.base_dir), "").lstrip("/")
                thumb_url = f"/media/{rel}"
            except Exception:
                thumb_url = None

        citations.append(Citation(
            moment_id=c.get("moment_id"),
            t_start=c.get("t_start", 0.0),
            t_end=c.get("t_end", 0.0),
            timestamp_str=c.get("timestamp_str", ""),
            type=c.get("type", "moment"),
            thumbnail=thumb_url,
            transcript=c.get("transcript"),
            caption=c.get("caption"),
            ocr=c.get("ocr"),
        ))

    return AskResponse(
        answer=result["answer"],
        citations=citations,
        confidence=result["confidence"],
        intent=result.get("intent", "factual"),
        verification=result.get("verification"),
    )
