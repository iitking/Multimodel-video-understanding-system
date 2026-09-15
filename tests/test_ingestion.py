"""Unit tests for media ingestion and FFmpeg utilities."""
import pytest
from pathlib import Path
from src.ingestion.ffmpeg_utils import check_ffmpeg, probe_video, extract_audio_16k_mono
from scripts.create_sample_video import create_synthetic_video

@pytest.fixture(scope="session")
def sample_video(tmp_path_factory) -> Path:
    temp_dir = tmp_path_factory.mktemp("video_test")
    vid_path = temp_dir / "test_sample.mp4"
    create_synthetic_video(vid_path, duration_sec=6)
    return vid_path

def test_ffmpeg_available():
    assert check_ffmpeg() is True

def test_probe_video(sample_video: Path):
    meta = probe_video(sample_video)
    assert meta["duration"] > 0
    assert meta["width"] == 1280
    assert meta["height"] == 720
    assert meta["fps"] > 0

def test_extract_audio(sample_video: Path, tmp_path: Path):
    audio_path = tmp_path / "audio.wav"
    out = extract_audio_16k_mono(sample_video, audio_path)
    assert out.exists()
    assert out.stat().st_size > 0
