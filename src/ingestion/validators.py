"""Validators for uploaded video files and inputs."""
from pathlib import Path
from typing import Tuple
from src.utils.config import pipeline_config

SUPPORTED_EXTENSIONS = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v"}
MAX_FILE_SIZE_BYTES = pipeline_config.get("ingestion", {}).get("max_video_size_mb", 1000) * 1024 * 1024

class ValidationError(Exception):
    pass

def validate_video_file(file_path: Path) -> Tuple[bool, str]:
    """Validates existence, extension, and file size."""
    p = Path(file_path)
    if not p.exists():
        return False, f"File does not exist: {p}"

    ext = p.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return False, f"Unsupported video format '{ext}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}"

    file_size = p.stat().st_size
    if file_size == 0:
        return False, "Uploaded file is empty (0 bytes)"

    if file_size > MAX_FILE_SIZE_BYTES:
        max_mb = MAX_FILE_SIZE_BYTES // (1024 * 1024)
        return False, f"File size exceeds maximum allowed limit of {max_mb} MB"

    return True, "Valid"
