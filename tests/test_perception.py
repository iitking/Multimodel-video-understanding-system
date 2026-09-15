"""Unit tests for scenes, keyframes, captioner, OCR, and detections."""
import pytest
from pathlib import Path
from src.perception.scenes import detect_scenes
from src.perception.keyframes import sample_keyframes_for_scenes
from src.perception.captioner import heuristic_frame_caption
from src.perception.detector import video_detector
from scripts.create_sample_video import create_synthetic_video

@pytest.fixture(scope="session")
def sample_video(tmp_path_factory) -> Path:
    temp_dir = tmp_path_factory.mktemp("perception_test")
    vid_path = temp_dir / "test_sample.mp4"
    create_synthetic_video(vid_path, duration_sec=9)
    return vid_path

def test_scene_detection(sample_video: Path):
    scenes = detect_scenes(sample_video)
    assert len(scenes) >= 1
    assert scenes[0][0] == 0.0

def test_keyframe_extraction(sample_video: Path, tmp_path: Path):
    scenes = [(0.0, 3.0), (3.0, 6.0), (6.0, 9.0)]
    kfs = sample_keyframes_for_scenes(sample_video, scenes, tmp_path, "test_v")
    assert len(kfs) == 3
    for s_idx, frames in kfs.items():
        assert len(frames) > 0
        assert frames[0].exists()

def test_heuristic_captioner(sample_video: Path, tmp_path: Path):
    scenes = [(0.0, 3.0)]
    kfs = sample_keyframes_for_scenes(sample_video, scenes, tmp_path, "test_cap")
    cap = heuristic_frame_caption(kfs[0][0])
    assert isinstance(cap, str)
    assert len(cap) > 5

def test_detector():
    res = video_detector.detect_objects_and_actions([], caption="Speaker presenting revenue chart on screen")
    assert "screen" in res["objects"]
    assert "presenting" in res["actions"]
