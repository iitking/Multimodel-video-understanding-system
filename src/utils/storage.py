"""Media storage manager handling directory layouts, paths, and URLs."""
import os
import shutil
from pathlib import Path
from typing import Optional
from src.utils.config import settings

class StorageManager:
    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir or settings.storage_dir).resolve()
        self.videos_dir = self.base_dir / "videos"
        self.audio_dir = self.base_dir / "audio"
        self.frames_dir = self.base_dir / "frames"
        self.clips_dir = self.base_dir / "clips"
        self.ensure_dirs()

    def ensure_dirs(self) -> None:
        for d in [self.base_dir, self.videos_dir, self.audio_dir, self.frames_dir, self.clips_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def get_video_dir(self, video_id: str) -> Path:
        p = self.videos_dir / video_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def get_video_frames_dir(self, video_id: str) -> Path:
        p = self.frames_dir / video_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def get_video_clips_dir(self, video_id: str) -> Path:
        p = self.clips_dir / video_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def get_audio_path(self, video_id: str) -> Path:
        return self.audio_dir / f"{video_id}.wav"

    def get_keyframe_path(self, video_id: str, timestamp_sec: float) -> Path:
        frames_dir = self.get_video_frames_dir(video_id)
        # Format as e.g. 000123_45.jpg for 123.45 seconds
        safe_time = f"{int(timestamp_sec):06d}_{int((timestamp_sec % 1) * 100):02d}"
        return frames_dir / f"{safe_time}.jpg"

    def get_clip_path(self, video_id: str, start_sec: float, end_sec: float) -> Path:
        clips_dir = self.get_video_clips_dir(video_id)
        safe_start = f"{int(start_sec):05d}"
        safe_end = f"{int(end_sec):05d}"
        return clips_dir / f"clip_{safe_start}_{safe_end}.mp4"

    def cleanup_video(self, video_id: str) -> None:
        """Deletes all media files associated with a video."""
        for d in [
            self.videos_dir / video_id,
            self.frames_dir / video_id,
            self.clips_dir / video_id,
        ]:
            if d.exists():
                shutil.rmtree(d, ignore_errors=True)
        audio = self.get_audio_path(video_id)
        if audio.exists():
            audio.unlink()

storage_manager = StorageManager()
