"""Builds unified multimodal Moment objects fusing audio, vision, OCR, and timeline."""
from pathlib import Path
from typing import List, Dict, Any, Tuple
from src.utils.logger import logger

def build_moment_objects(
    video_id: str,
    scenes: List[Tuple[float, float]],
    aligned_speech: List[Dict[str, Any]],
    scene_keyframes: Dict[int, List[Path]],
    scene_captions: Dict[int, str],
    scene_ocr: Dict[int, List[str]],
    scene_detections: Dict[int, Dict[str, List[str]]],
    scene_audio_events: Dict[int, List[str]],
) -> List[Dict[str, Any]]:
    """
    Constructs structured moment records ready for DB persistence and indexing.
    """
    moments: List[Dict[str, Any]] = []

    for idx, (t_start, t_end) in enumerate(scenes):
        speech = aligned_speech[idx] if idx < len(aligned_speech) else {}
        transcript = speech.get("transcript", "")
        speakers = speech.get("speakers", ["SPEAKER_00"])

        keyframes = scene_keyframes.get(idx, [])
        keyframe_paths = [str(p) for p in keyframes]
        thumbnail = keyframe_paths[0] if keyframe_paths else None

        caption = scene_captions.get(idx, "")
        ocr_tokens = scene_ocr.get(idx, [])
        detections = scene_detections.get(idx, {})
        objects = detections.get("objects", [])
        actions = detections.get("actions", [])
        audio_events = scene_audio_events.get(idx, ["speech"])

        moment_id = f"{video_id}_m_{idx:03d}"
        moment_data = {
            "id": moment_id,
            "video_id": video_id,
            "moment_index": idx,
            "t_start": t_start,
            "t_end": t_end,
            "transcript": transcript,
            "speakers": speakers,
            "caption": caption,
            "ocr_text": ocr_tokens,
            "objects": objects,
            "actions": actions,
            "audio_events": audio_events,
            "keyframes": keyframe_paths,
            "primary_thumbnail": thumbnail,
        }
        moments.append(moment_data)

    logger.info(f"Built {len(moments)} unified multimodal moments for video {video_id}.")
    return moments
