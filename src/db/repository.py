"""Database repository with CRUD operations for all entities."""
from typing import List, Optional, Dict, Any
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from src.db.models import Video, Moment, Chapter, Highlight, Job

class VideoRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_video(
        self,
        title: str,
        filename: str,
        filepath: str,
        duration: float = 0.0,
        fps: float = 0.0,
        width: int = 0,
        height: int = 0,
        file_size_bytes: int = 0,
        video_id: Optional[str] = None,
    ) -> Video:
        kw: Dict[str, Any] = {
            "title": title,
            "filename": filename,
            "filepath": filepath,
            "duration": duration,
            "fps": fps,
            "width": width,
            "height": height,
            "file_size_bytes": file_size_bytes,
        }
        if video_id:
            kw["id"] = video_id
        video = Video(**kw)
        self.session.add(video)
        await self.session.commit()
        await self.session.refresh(video)
        return video

    async def get_video(self, video_id: str) -> Optional[Video]:
        stmt = (
            select(Video)
            .where(Video.id == video_id)
            .options(
                selectinload(Video.moments),
                selectinload(Video.chapters),
                selectinload(Video.highlights),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def list_videos(self) -> List[Video]:
        stmt = select(Video).order_by(Video.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_video_status(
        self,
        video_id: str,
        status: str,
        stage: str,
        progress_pct: int,
        error_message: Optional[str] = None,
    ) -> None:
        values: Dict[str, Any] = {
            "status": status,
            "current_stage": stage,
            "progress_pct": progress_pct,
        }
        if error_message is not None:
            values["error_message"] = error_message
        stmt = update(Video).where(Video.id == video_id).values(**values)
        await self.session.execute(stmt)
        await self.session.commit()

    async def update_video_metadata(
        self,
        video_id: str,
        duration: float,
        fps: float,
        width: int,
        height: int,
    ) -> None:
        stmt = (
            update(Video)
            .where(Video.id == video_id)
            .values(duration=duration, fps=fps, width=width, height=height)
        )
        await self.session.execute(stmt)
        await self.session.commit()

    async def update_video_summaries(
        self,
        video_id: str,
        summary: str,
        summary_short: str,
    ) -> None:
        stmt = (
            update(Video)
            .where(Video.id == video_id)
            .values(summary=summary, summary_short=summary_short)
        )
        await self.session.execute(stmt)
        await self.session.commit()

    async def delete_video(self, video_id: str) -> bool:
        stmt = delete(Video).where(Video.id == video_id)
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0

    # --- Moments ---
    async def create_moments(self, moments_data: List[Dict[str, Any]]) -> List[Moment]:
        moments = [Moment(**data) for data in moments_data]
        self.session.add_all(moments)
        await self.session.commit()
        return moments

    async def get_moments_by_video(self, video_id: str) -> List[Moment]:
        stmt = (
            select(Moment)
            .where(Moment.video_id == video_id)
            .order_by(Moment.moment_index.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_moment(self, moment_id: str) -> Optional[Moment]:
        stmt = select(Moment).where(Moment.id == moment_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    # --- Chapters ---
    async def create_chapters(self, chapters_data: List[Dict[str, Any]]) -> List[Chapter]:
        allowed = {"id", "video_id", "chapter_index", "t_start", "t_end", "title", "summary", "thumbnail"}
        clean = [{k: v for k, v in d.items() if k in allowed} for d in chapters_data]
        chapters = [Chapter(**data) for data in clean]
        self.session.add_all(chapters)
        await self.session.commit()
        return chapters

    async def get_chapters_by_video(self, video_id: str) -> List[Chapter]:
        stmt = (
            select(Chapter)
            .where(Chapter.video_id == video_id)
            .order_by(Chapter.chapter_index.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # --- Highlights ---
    async def create_highlights(self, highlights_data: List[Dict[str, Any]]) -> List[Highlight]:
        allowed = {"id", "video_id", "t_start", "t_end", "score", "reason", "clip_path"}
        clean = [{k: v for k, v in d.items() if k in allowed} for d in highlights_data]
        highlights = [Highlight(**data) for data in clean]
        self.session.add_all(highlights)
        await self.session.commit()
        return highlights

    async def get_highlights_by_video(self, video_id: str) -> List[Highlight]:
        stmt = (
            select(Highlight)
            .where(Highlight.video_id == video_id)
            .order_by(Highlight.score.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # --- Jobs ---
    async def create_job(self, video_id: str, stage: str = "queued") -> Job:
        job = Job(video_id=video_id, stage=stage, status="pending", progress_pct=0)
        self.session.add(job)
        await self.session.commit()
        await self.session.refresh(job)
        return job

    async def update_job(
        self,
        job_id: str,
        stage: str,
        status: str,
        progress_pct: int,
        error_message: Optional[str] = None,
    ) -> None:
        values: Dict[str, Any] = {
            "stage": stage,
            "status": status,
            "progress_pct": progress_pct,
        }
        if error_message:
            values["error_message"] = error_message
        stmt = update(Job).where(Job.id == job_id).values(**values)
        await self.session.execute(stmt)
        await self.session.commit()
