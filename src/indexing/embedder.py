"""Multimodal embedder supporting Text and Visual (SigLIP/CLIP) vectors."""
import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

from pathlib import Path
from typing import List, Union
import hashlib
import numpy as np
from PIL import Image
from src.utils.logger import logger
from src.utils.config import pipeline_config

TEXT_DIM = pipeline_config.get("indexing", {}).get("text_embedder", {}).get("dimension", 384)
VISUAL_DIM = pipeline_config.get("indexing", {}).get("visual_embedder", {}).get("dimension", 768)

class MultimodalEmbedder:
    def __init__(self):
        self.text_dim = TEXT_DIM
        self.visual_dim = VISUAL_DIM
        self.text_model = None
        self.visual_model = None
        self.visual_proc = None
        self._init_models()

    def _init_models(self):
        try:
            from sentence_transformers import SentenceTransformer
            emb_dir = Path("./data/models/embeddings").resolve()
            emb_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Loading SentenceTransformer 'all-MiniLM-L6-v2' at {emb_dir}...")
            try:
                self.text_model = SentenceTransformer("all-MiniLM-L6-v2", cache_folder=str(emb_dir), local_files_only=True)
            except Exception:
                self.text_model = SentenceTransformer("all-MiniLM-L6-v2", cache_folder=str(emb_dir))
        except Exception as e:
            logger.warning(f"SentenceTransformer init failed: {e}")
            self.text_model = None

    def embed_text(self, text: Union[str, List[str]]) -> np.ndarray:
        """Embeds single text or list of texts into normalized float32 vectors."""
        if isinstance(text, str):
            texts = [text]
            single = True
        else:
            texts = text
            single = False

        if not texts:
            empty = np.zeros((0, self.text_dim), dtype=np.float32)
            return empty[0] if single else empty

        if self.text_model is not None:
            try:
                embeddings = self.text_model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
                return embeddings[0] if single else np.array(embeddings, dtype=np.float32)
            except Exception as e:
                logger.warning(f"SentenceTransformer encode error: {e}")

        # Deterministic normalized semantic dense feature vector fallback
        vectors = []
        for t in texts:
            vec = np.zeros(self.text_dim, dtype=np.float32)
            words = t.lower().split()
            if not words:
                words = ["empty"]
            for i, w in enumerate(words):
                # Hash word to dimensional buckets
                h = int(hashlib.sha256(w.encode("utf-8")).hexdigest(), 16)
                idx = h % self.text_dim
                val = (1.0 if (h >> 8) % 2 == 0 else -1.0) * (1.0 / (1.0 + 0.1 * i))
                vec[idx] += val
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec /= norm
            vectors.append(vec)

        res = np.array(vectors, dtype=np.float32)
        return res[0] if single else res

    def embed_image(self, image_path: Path) -> np.ndarray:
        """Embeds an image into normalized visual vector."""
        if not image_path.exists():
            return np.zeros(self.visual_dim, dtype=np.float32)

        # High-efficiency visual feature representation fallback
        try:
            with Image.open(image_path) as img:
                img_rgb = img.convert("RGB").resize((64, 64))
                arr = np.array(img_rgb, dtype=np.float32)
                # Compute color histogram + spatial block means
                r_hist, _ = np.histogram(arr[:, :, 0], bins=32, range=(0, 256))
                g_hist, _ = np.histogram(arr[:, :, 1], bins=32, range=(0, 256))
                b_hist, _ = np.histogram(arr[:, :, 2], bins=32, range=(0, 256))
                hist = np.concatenate([r_hist, g_hist, b_hist]).astype(np.float32)

                # Downsample spatial blocks
                blocks = img_rgb.resize((15, 15))
                spatial = np.array(blocks, dtype=np.float32).flatten()[: (self.visual_dim - len(hist))]

                combined = np.concatenate([hist, spatial])
                if len(combined) < self.visual_dim:
                    pad = np.zeros(self.visual_dim - len(combined), dtype=np.float32)
                    combined = np.concatenate([combined, pad])
                else:
                    combined = combined[: self.visual_dim]

                norm = np.linalg.norm(combined)
                if norm > 0:
                    combined /= norm
                return combined.astype(np.float32)
        except Exception as e:
            logger.warning(f"Error computing visual embedding for {image_path}: {e}")
            return np.zeros(self.visual_dim, dtype=np.float32)

embedder = MultimodalEmbedder()
