"""Temporal alignment of speech transcripts and speaker labels with scene boundaries."""
from typing import List, Dict, Any, Tuple

def align_transcript_to_scenes(
    scenes: List[Tuple[float, float]],
    transcript_segments: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Aligns timestamped transcript segments to scene boundaries.
    Returns for each scene:
        {
            "transcript": "concatenated text...",
            "speakers": ["SPEAKER_00", ...],
            "segments": [...]
        }
    """
    aligned: List[Dict[str, Any]] = []

    for s_start, s_end in scenes:
        scene_texts: List[str] = []
        scene_speakers: List[str] = []
        scene_segs: List[Dict[str, Any]] = []

        for seg in transcript_segments:
            seg_start = seg.get("start", 0.0)
            seg_end = seg.get("end", 0.0)
            text = seg.get("text", "").strip()
            speaker = seg.get("speaker", "SPEAKER_00")

            # Check overlap between [s_start, s_end] and [seg_start, seg_end]
            overlap_start = max(s_start, seg_start)
            overlap_end = min(s_end, seg_end)
            overlap = overlap_end - overlap_start

            seg_len = max(0.1, seg_end - seg_start)
            # If at least 30% of segment falls in scene, or midpoint falls in scene
            midpoint = (seg_start + seg_end) / 2.0
            if (s_start <= midpoint <= s_end) or (overlap / seg_len >= 0.3):
                if text and text not in scene_texts:
                    scene_texts.append(text)
                if speaker and speaker not in scene_speakers:
                    scene_speakers.append(speaker)
                scene_segs.append(seg)

        full_transcript = " ".join(scene_texts)
        aligned.append({
            "t_start": s_start,
            "t_end": s_end,
            "transcript": full_transcript,
            "speakers": scene_speakers or ["SPEAKER_00"],
            "segments": scene_segs
        })

    return aligned
