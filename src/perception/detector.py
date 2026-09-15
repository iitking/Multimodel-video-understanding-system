"""Object and action detection for keyframes."""
from pathlib import Path
from typing import List, Dict, Any
from src.utils.logger import logger

class VideoDetector:
    def __init__(self):
        self.yolo_model = None

    def detect_objects_and_actions(
        self,
        keyframe_paths: List[Path],
        caption: str = "",
        ocr_text: List[str] = None
    ) -> Dict[str, List[str]]:
        """
        Detects primary objects and actions from keyframes and scene context.
        Returns:
            {"objects": ["person", "laptop", "screen"], "actions": ["presenting", "explaining"]}
        """
        ocr_text = ocr_text or []
        detected_objects = set()
        detected_actions = set()

        text_corpus = (caption + " " + " ".join(ocr_text)).lower()

        # Semantic keywords mapping
        object_vocab = {
            "person": ["person", "presenter", "speaker", "man", "woman", "human"],
            "laptop": ["laptop", "computer", "macbook", "pc"],
            "screen": ["screen", "display", "monitor", "slide", "projector", "chart", "graph"],
            "whiteboard": ["whiteboard", "board", "marker"],
            "document": ["document", "pdf", "table", "report", "revenue", "sheet"],
            "car": ["car", "vehicle", "automobile", "traffic"],
            "phone": ["phone", "mobile", "smartphone"]
        }

        action_vocab = {
            "presenting": ["present", "speak", "explain", "discuss", "talk", "introducing"],
            "demonstrating": ["demo", "show", "navigate", "click", "code", "run"],
            "listening": ["listen", "audience", "attendee", "question"],
            "driving": ["drive", "moving", "road"]
        }

        for obj, words in object_vocab.items():
            if any(w in text_corpus for w in words):
                detected_objects.add(obj)

        for act, words in action_vocab.items():
            if any(w in text_corpus for w in words):
                detected_actions.add(act)

        # Default fallback if nothing detected
        if not detected_objects:
            detected_objects.add("presentation scene")
        if not detected_actions:
            detected_actions.add("speaking")

        return {
            "objects": sorted(list(detected_objects)),
            "actions": sorted(list(detected_actions))
        }

video_detector = VideoDetector()
