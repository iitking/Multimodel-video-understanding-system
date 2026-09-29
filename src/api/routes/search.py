"""Multimodal semantic search across moments and videos."""
from typing import Optional, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.query.retriever import hybrid_retriever
from src.utils.storage import storage_manager

router = APIRouter(prefix="/search", tags=["search"])

class SearchRequest(BaseModel):
    query: str
    video_id: Optional[str] = None
    top_k: Optional[int] = 10

class MomentHit(BaseModel):
    moment_id: str
    video_id: str
    t_start: float
    t_end: float
    score: float
    modalities: List[str]
    transcript: str
    caption: str
    ocr: List[str]
    thumbnail_url: Optional[str] = None

class SearchResponse(BaseModel):
    query: str
    total_hits: int
    hits: List[MomentHit]

@router.post("", response_model=SearchResponse)
async def search_video_moments(req: SearchRequest):
    """Hybrid semantic search (BM25 + Visual + Text Vector RRF)."""
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    results = hybrid_retriever.retrieve(
        query=req.query,
        video_id=req.video_id,
        top_k=req.top_k or 10,
    )

    hits = []
    for r in results:
        payload = r.get("payload", {})
        thumb = payload.get("primary_thumbnail")
        thumb_url = None
        if thumb:
            try:
                rel = str(thumb).replace(str(storage_manager.base_dir), "").lstrip("/")
                thumb_url = f"/media/{rel}"
            except Exception:
                thumb_url = None

        hits.append(MomentHit(
            moment_id=r.get("moment_id", ""),
            video_id=payload.get("video_id", req.video_id or ""),
            t_start=r.get("t_start", 0.0),
            t_end=r.get("t_end", 0.0),
            score=r.get("score", 0.0),
            modalities=r.get("modalities", []),
            transcript=payload.get("transcript", ""),
            caption=payload.get("caption", ""),
            ocr=payload.get("ocr_text", []),
            thumbnail_url=thumb_url,
        ))

    return SearchResponse(
        query=req.query,
        total_hits=len(hits),
        hits=hits,
    )
