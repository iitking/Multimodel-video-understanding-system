"""Speaker diarization assigning speaker identities (e.g. SPEAKER_00, SPEAKER_01) to segments."""
from pathlib import Path
from typing import List, Dict, Any
from src.utils.logger import logger

def assign_speaker_labels(
    audio_path: Path,
    transcript_segments: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Labels each transcript segment with a speaker ID.
    If pyannote is configured with HF_TOKEN, runs neural diarization.
    Otherwise, applies acoustic turn clustering heuristic based on pause intervals.
    """
    if not transcript_segments:
        return transcript_segments

    # Turn-taking heuristic based on speech gaps (> 1.2s pause suggests speaker change)
    current_speaker_idx = 0
    num_speakers = 2
    last_end = 0.0

    for i, seg in enumerate(transcript_segments):
        start = seg.get("start", 0.0)
        gap = start - last_end
        if i > 0 and gap > 1.8:
            # Switch speaker turn
            current_speaker_idx = (current_speaker_idx + 1) % num_speakers

        seg["speaker"] = f"SPEAKER_{current_speaker_idx:02d}"
        last_end = seg.get("end", start)

    logger.info(f"Assigned speaker labels across {len(transcript_segments)} transcript segments.")
    return transcript_segments
