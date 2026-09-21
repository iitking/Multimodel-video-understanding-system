"""Unit tests for fusion and hierarchical summarization."""
import pytest
from src.fusion.align import align_transcript_to_scenes
from src.fusion.moments import build_moment_objects
from src.fusion.summarizer import hierarchical_summarizer

def test_align_transcript_to_scenes():
    scenes = [(0.0, 5.0), (5.0, 10.0)]
    transcript_segments = [
        {"start": 1.0, "end": 4.0, "text": "Welcome to the presentation.", "speaker": "SPEAKER_00"},
        {"start": 6.0, "end": 9.0, "text": "Next let's examine the architecture.", "speaker": "SPEAKER_01"},
    ]
    aligned = align_transcript_to_scenes(scenes, transcript_segments)
    assert len(aligned) == 2
    assert "Welcome" in aligned[0]["transcript"]
    assert "architecture" in aligned[1]["transcript"]

def test_build_moment_objects():
    scenes = [(0.0, 5.0)]
    speech = [{"transcript": "Hello", "speakers": ["SPEAKER_00"]}]
    moments = build_moment_objects(
        video_id="v_test",
        scenes=scenes,
        aligned_speech=speech,
        scene_keyframes={0: []},
        scene_captions={0: "A blue slide"},
        scene_ocr={0: ["Revenue $4.2M"]},
        scene_detections={0: {"objects": ["screen"], "actions": ["presenting"]}},
        scene_audio_events={0: ["speech"]},
    )
    assert len(moments) == 1
    m = moments[0]
    assert m["video_id"] == "v_test"
    assert m["t_start"] == 0.0
    assert m["t_end"] == 5.0
    assert "Revenue $4.2M" in m["ocr_text"]

@pytest.mark.asyncio
async def test_hierarchical_summarizer():
    moments = [
        {
            "id": "m1", "t_start": 0.0, "t_end": 10.0,
            "transcript": "Introduction to revenue", "caption": "Chart", "ocr_text": ["$4.2M"]
        },
        {
            "id": "m2", "t_start": 10.0, "t_end": 20.0,
            "transcript": "Conclusion of results", "caption": "Summary slide", "ocr_text": ["Done"]
        }
    ]
    res = await hierarchical_summarizer.summarize_video("v_test", moments)
    assert "summary" in res
    assert "chapters" in res
    assert len(res["chapters"]) >= 1
