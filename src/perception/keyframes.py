"""Keyframe extraction, adaptive sampling, and perceptual hash deduplication."""
from pathlib import Path
from typing import List, Tuple, Dict, Optional
import cv2
import numpy as np
from PIL import Image
from src.utils.logger import logger
from src.utils.config import pipeline_config
from src.ingestion.ffmpeg_utils import extract_frame_at_timestamp

def compute_phash(image_path: Path, hash_size: int = 8) -> int:
    """Computes a 64-bit perceptual hash for near-duplicate frame detection."""
    try:
        with Image.open(image_path) as img:
            img = img.convert("L").resize((hash_size, hash_size), Image.Resampling.LANCZOS)
            pixels = np.array(img, dtype=np.float32)
            avg = pixels.mean()
            diff = pixels > avg
            # Pack bits
            hash_val = 0
            for bit in diff.flatten():
                hash_val = (hash_val << 1) | int(bit)
            return hash_val
    except Exception as e:
        logger.warning(f"Error computing pHash for {image_path}: {e}")
        return 0

def hamming_distance(h1: int, h2: int) -> int:
    """Computes bitwise Hamming distance between two hashes."""
    return bin(h1 ^ h2).count("1")

def sample_keyframes_for_scenes(
    video_path: Path,
    scenes: List[Tuple[float, float]],
    output_dir: Path,
    video_id: str,
) -> Dict[int, List[Path]]:
    """
    Extracts keyframes for each scene.
    Selects representative timestamps (e.g. 25% and 75% into scene, or middle),
    saves them to output_dir, and deduplicates near-identical frames.
    Returns: {scene_index: [Path to keyframe, ...]}
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    cfg = pipeline_config.get("perception", {}).get("keyframes", {})
    max_frames_per_scene = int(cfg.get("max_frames_per_scene", 3))
    dedup_threshold = int(cfg.get("phash_dedup_threshold", 6))

    scene_keyframes: Dict[int, List[Path]] = {}
    seen_hashes: List[Tuple[int, Path]] = []

    for idx, (t0, t1) in enumerate(scenes):
        duration = t1 - t0
        timestamps: List[float] = []

        if duration < 3.0:
            timestamps = [t0 + duration / 2.0]
        elif duration < 8.0:
            timestamps = [t0 + duration * 0.3, t0 + duration * 0.7]
        else:
            timestamps = [
                t0 + duration * 0.2,
                t0 + duration * 0.5,
                t0 + duration * 0.8
            ][:max_frames_per_scene]

        extracted_for_scene: List[Path] = []
        for ts in timestamps:
            ts_sec = round(ts, 2)
            frame_name = f"{video_id}_s{idx:03d}_{int(ts_sec):05d}.jpg"
            frame_path = output_dir / frame_name

            if not frame_path.exists():
                success = extract_frame_at_timestamp(video_path, ts_sec, frame_path)
                if not success:
                    continue

            # Check perceptual hash against already seen frames in this video
            f_hash = compute_phash(frame_path)
            is_dup = False
            for prev_hash, _ in seen_hashes:
                if hamming_distance(f_hash, prev_hash) <= dedup_threshold:
                    is_dup = True
                    break

            if not is_dup or len(extracted_for_scene) == 0:
                seen_hashes.append((f_hash, frame_path))
                extracted_for_scene.append(frame_path)

        scene_keyframes[idx] = extracted_for_scene

    total_frames = sum(len(v) for v in scene_keyframes.values())
    logger.info(f"Extracted {total_frames} unique keyframes across {len(scenes)} scenes.")
    return scene_keyframes
