"""Optical Character Recognition (OCR) on video keyframes with slide deduplication."""
from pathlib import Path
from typing import List, Dict, Any, Set
import re
from PIL import Image
from src.utils.logger import logger
from src.utils.config import pipeline_config

class VideoOCR:
    def __init__(self):
        self.enabled = pipeline_config.get("perception", {}).get("ocr", {}).get("enabled", True)
        self.reader = None
        self._init_reader()

    def _init_reader(self):
        try:
            import easyocr
            model_dir = Path("./data/models/easyocr").resolve()
            model_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Initializing EasyOCR reader (en) at {model_dir}...")
            self.reader = easyocr.Reader(["en"], gpu=False, model_storage_directory=str(model_dir))
        except Exception as e:
            logger.warning(f"EasyOCR reader init failed: {e}")
            self.reader = None

    def extract_text(self, image_path: Path) -> List[str]:
        """Extracts text tokens from an image frame."""
        if not self.enabled or not image_path.exists():
            return []

        # 1. EasyOCR if available
        if self.reader is not None:
            try:
                results = self.reader.readtext(str(image_path))
                text_lines = []
                for bbox, text, conf in results:
                    cleaned = text.strip()
                    if conf > 0.4 and len(cleaned) >= 2:
                        text_lines.append(cleaned)
                return self.deduplicate_lines(text_lines)
            except Exception as e:
                logger.warning(f"EasyOCR extraction failed: {e}")

        # 2. Basic fallback: image text placeholder
        return []

    def extract_text_for_keyframes(self, keyframe_paths: List[Path]) -> List[str]:
        """Extracts and consolidates OCR text from multiple keyframes of a scene."""
        all_lines: List[str] = []
        for p in keyframe_paths:
            lines = self.extract_text(p)
            for line in lines:
                if line not in all_lines:
                    all_lines.append(line)
        return self.deduplicate_lines(all_lines)

    @staticmethod
    def deduplicate_lines(lines: List[str]) -> List[str]:
        seen = set()
        deduped = []
        for line in lines:
            normalized = re.sub(r"\s+", " ", line.strip().lower())
            if normalized and normalized not in seen:
                seen.add(normalized)
                deduped.append(line.strip())
        return deduped

video_ocr = VideoOCR()
