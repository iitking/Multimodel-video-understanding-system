"""Background task runner for executing video processing pipelines asynchronously."""
import asyncio
from src.utils.logger import logger
from src.db.session import AsyncSessionLocal
from src.workers.pipeline import process_video_pipeline

async def run_pipeline_task(video_id: str) -> None:
    """Runs the pipeline inside an isolated async database session."""
    logger.info(f"Triggering background pipeline task for video: {video_id}")
    async with AsyncSessionLocal() as session:
        try:
            await process_video_pipeline(video_id, session)
        except Exception as e:
            logger.error(f"Error in background task for {video_id}: {e}")

def schedule_video_processing(video_id: str) -> None:
    """Schedules the pipeline execution without blocking."""
    asyncio.create_task(run_pipeline_task(video_id))
