"""Clip extractor and highlight detection based on multimodal activity scoring."""
from pathlib import Path
from typing import List, Dict, Any
from src.utils.logger import logger
from src.utils.storage import storage_manager
from src.ingestion.ffmpeg_utils import extract_clip

class VideoClipper:
    def detect_highlights(self, video_path: Path, moments: List[Dict[str, Any]], top_n: int = 5) -> List[Dict[str, Any]]:
        """
        Calculates multimodal interest score for each moment:
        - Audio events (applause, excitement, speech density)
        - Visual activity (objects count, slide/scene changes)
        - OCR & transcript information density
        """
        if not moments:
            return []

        scored_moments = []
        for m in moments:
            score = 0.0
            reasons = []

            # Audio activity score
            audio_events = m.get("audio_events", [])
            if "applause_or_cheering" in audio_events:
                score += 0.4
                reasons.append("Audience applause / cheer")
            elif "background_music" in audio_events:
                score += 0.2
                reasons.append("Musical accentuation")

            # OCR / Slide score
            ocr_text = m.get("ocr_text", [])
            if ocr_text:
                score += 0.25
                reasons.append("Key visual slide or diagram")

            # Speech density
            transcript = m.get("transcript", "")
            word_count = len(transcript.split())
            if word_count > 25:
                score += 0.2
                reasons.append("Dense verbal explanation")

            # Visual objects
            objects = m.get("objects", [])
            if len(objects) >= 2:
                score += 0.15

            if not reasons:
                reasons.append("Notable scene transition")

            scored_moments.append({
                "moment_id": m.get("id"),
                "t_start": m.get("t_start", 0.0),
                "t_end": m.get("t_end", 0.0),
                "score": round(min(1.0, score + 0.2), 2),
                "reason": ", ".join(reasons),
                "thumbnail": m.get("primary_thumbnail"),
            })

        scored_moments.sort(key=lambda x: x["score"], reverse=True)
        top_highlights = scored_moments[:top_n]

        v_id = moments[0].get("video_id", "video") if moments else "video"
        for h in top_highlights:
            h["video_id"] = v_id
            try:
                clip_file = storage_manager.get_clip_path(
                    v_id,
                    h["t_start"],
                    h["t_end"]
                )
                if not clip_file.exists():
                    extract_clip(video_path, h["t_start"], h["t_end"], clip_file)
                h["clip_path"] = str(clip_file)
            except Exception as e:
                logger.warning(f"Error extracting highlight clip: {e}")
                h["clip_path"] = None

        return top_highlights

    def create_custom_clip(self, video_path: Path, video_id: str, start_sec: float, end_sec: float) -> Path:
        """Extracts a user-requested custom slice."""
        clip_path = storage_manager.get_clip_path(video_id, start_sec, end_sec)
        return extract_clip(video_path, start_sec, end_sec, clip_path)

video_clipper = VideoClipper()
