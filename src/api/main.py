"""FastAPI main application entrypoint with routes, CORS, media mounts, and lifespans."""
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.utils.logger import logger
from src.utils.config import settings
from src.utils.storage import storage_manager
from src.db.session import init_db
from src.api.routes.videos import router as videos_router
from src.api.routes.search import router as search_router
from src.api.routes.qa import router as qa_router
from src.api.routes.summary import router as summary_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Multimodal Video Understanding System...")
    # Initialize DB tables
    await init_db()
    # Ensure storage paths exist
    storage_manager.ensure_dirs()
    yield
    logger.info("Shutting down MVU System...")

app = FastAPI(
    title="Multimodal Video Understanding API",
    description="Video perception, multimodal hybrid search, temporal reasoning, and agentic QA.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount media directory for thumbnails, frames, and extracted clips
media_path = Path(storage_manager.base_dir).resolve()
media_path.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(media_path)), name="media")

# Include Routers
app.include_router(videos_router)
app.include_router(search_router)
app.include_router(qa_router)
app.include_router(summary_router)

@app.get("/health", tags=["ops"])
async def health_check():
    return {
        "status": "healthy",
        "version": "0.1.0",
        "storage_dir": str(storage_manager.base_dir),
    }

@app.get("/metrics", tags=["ops"])
async def get_metrics():
    return {
        "active_workers": 1,
        "models_loaded": {
            "asr": "faster-whisper/base",
            "embedder": "all-MiniLM-L6-v2",
            "vlm": "gemini-1.5-flash / fallback",
        }
    }

# Mount built frontend if available
frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
