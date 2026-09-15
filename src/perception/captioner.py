"""Visual Language Model (VLM) frame captioning with multi-provider and offline fallbacks."""
import base64
from pathlib import Path
from typing import List, Optional
import httpx
from PIL import Image
import cv2
import numpy as np

from src.utils.logger import logger
from src.utils.config import settings, models_config

CAPTION_PROMPT = models_config.get("prompts", {}).get("caption", (
    "Provide a concise, factual description (1-2 sentences) of this video frame: "
    "identify people, key objects, visible charts or slides, and actions taking place."
))

def encode_image_base64(image_path: Path) -> str:
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def heuristic_frame_caption(image_path: Path) -> str:
    """Offline heuristic visual analyzer generating descriptive tags from image properties."""
    try:
        img_bgr = cv2.imread(str(image_path))
        if img_bgr is None:
            return "Video frame."

        h, w, c = img_bgr.shape
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        brightness = float(np.mean(gray))

        # Detect high contrast / slide / diagram features
        edges = cv2.Canny(gray, 50, 150)
        edge_density = float(np.count_nonzero(edges)) / (h * w)

        features = []
        if edge_density > 0.08:
            features.append("structured graphic or text slide")
        elif edge_density > 0.03:
            features.append("presentation or room scene")
        else:
            features.append("clean scene")

        if brightness > 180:
            features.append("bright background")
        elif brightness < 60:
            features.append("dark indoor setting")
        else:
            features.append("standard lighting")

        return f"A video scene displaying {', '.join(features)}."
    except Exception as e:
        logger.warning(f"Heuristic caption error for {image_path}: {e}")
        return "Video scene keyframe."

class FrameCaptioner:
    def __init__(self):
        self.gemini_key = settings.gemini_api_key
        self.openai_key = settings.openai_api_key

    async def caption_frame(self, image_path: Path) -> str:
        """Captions a single keyframe."""
        if not image_path.exists():
            return ""

        # 1. Try Gemini API if key is available
        if self.gemini_key:
            try:
                b64_data = encode_image_base64(image_path)
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.gemini_key}"
                payload = {
                    "contents": [{
                        "parts": [
                            {"text": CAPTION_PROMPT},
                            {"inline_data": {"mime_type": "image/jpeg", "data": b64_data}}
                        ]
                    }],
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 100}
                }
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        candidates = data.get("candidates", [])
                        if candidates:
                            text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                            if text:
                                return text.strip()
            except Exception as e:
                logger.warning(f"Gemini API captioning failed: {e}")

        # 2. Try OpenAI Vision if key is available
        if self.openai_key:
            try:
                b64_data = encode_image_base64(image_path)
                url = "https://api.openai.com/v1/chat/completions"
                headers = {"Authorization": f"Bearer {self.openai_key}"}
                payload = {
                    "model": "gpt-4o-mini",
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": CAPTION_PROMPT},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_data}"}}
                            ]
                        }
                    ],
                    "max_tokens": 100
                }
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        choices = data.get("choices", [])
                        if choices:
                            text = choices[0].get("message", {}).get("content", "")
                            if text:
                                return text.strip()
            except Exception as e:
                logger.warning(f"OpenAI Vision captioning failed: {e}")

        # 3. Fallback: heuristic descriptive tagger
        return heuristic_frame_caption(image_path)

    async def caption_frames_batch(self, image_paths: List[Path]) -> List[str]:
        captions = []
        for p in image_paths:
            cap = await self.caption_frame(p)
            captions.append(cap)
        return captions

frame_captioner = FrameCaptioner()
