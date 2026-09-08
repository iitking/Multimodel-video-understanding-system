"""Video downloader supporting direct URLs and permitted online video URLs."""
import subprocess
import shutil
from pathlib import Path
from urllib.parse import urlparse
import httpx
from src.utils.logger import logger

class DownloadError(Exception):
    pass

async def download_video(url: str, output_path: Path) -> Path:
    """Downloads a video from a direct URL or via yt-dlp if available."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    parsed = urlparse(url)

    # If it is a direct video link ending in common video extensions
    if any(parsed.path.lower().endswith(ext) for ext in [".mp4", ".mkv", ".mov", ".webm", ".avi"]):
        logger.info(f"Downloading direct video stream: {url}")
        async with httpx.AsyncClient(follow_redirects=True, timeout=120.0) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                raise DownloadError(f"HTTP {resp.status_code} downloading video from {url}")
            with open(output_path, "wb") as f:
                f.write(resp.content)
        return output_path

    # Check for yt-dlp
    if shutil.which("yt-dlp"):
        logger.info(f"Downloading video via yt-dlp: {url}")
        cmd = [
            "yt-dlp",
            "-f", "bestvideo[height<=720]+bestaudio/best[height<=720]/best",
            "--merge-output-format", "mp4",
            "-o", str(output_path),
            url
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise DownloadError(f"yt-dlp error: {res.stderr}")
        return output_path

    raise DownloadError("URL is not a direct video file and yt-dlp is not installed.")
