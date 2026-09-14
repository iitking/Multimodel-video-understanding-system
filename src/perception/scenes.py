"""Scene and shot boundary detection using PySceneDetect and visual fallback."""
from pathlib import Path
from typing import List, Tuple
from scenedetect import detect, ContentDetector, AdaptiveDetector
from src.utils.logger import logger
from src.utils.config import pipeline_config
from src.ingestion.ffmpeg_utils import probe_video

def detect_scenes(video_path: Path) -> List[Tuple[float, float]]:
    """Detects scene boundaries in seconds [(t_start, t_end), ...]."""
    cfg = pipeline_config.get("perception", {}).get("scenes", {})
    detector_type = cfg.get("detector", "adaptive")
    threshold = float(cfg.get("threshold", 3.0))
    min_len = float(cfg.get("min_scene_len_sec", 1.5))
    max_len = float(cfg.get("max_scene_len_sec", 45.0))

    meta = probe_video(video_path)
    duration = meta.get("duration", 0.0)
    if duration <= 0:
        return [(0.0, 1.0)]

    detector = AdaptiveDetector(adaptive_threshold=threshold) if detector_type == "adaptive" else ContentDetector(threshold=27.0)

    scenes: List[Tuple[float, float]] = []
    try:
        scene_list = detect(str(video_path), detector)
        for s in scene_list:
            t0 = round(s[0].seconds if hasattr(s[0], "seconds") else s[0].get_seconds(), 2)
            t1 = round(s[1].seconds if hasattr(s[1], "seconds") else s[1].get_seconds(), 2)
            # Enforce minimum scene duration
            if t1 - t0 >= min_len:
                scenes.append((t0, t1))
    except Exception as e:
        logger.warning(f"PySceneDetect encountered an issue ({e}), falling back to adaptive window segmentation.")

    # Fallback or subdivide scenes that exceed max_len
    if not scenes:
        # Uniform chunking if no scene cuts detected
        step = min(max_len, max(min_len, duration / 5.0))
        cur = 0.0
        while cur < duration:
            nxt = min(duration, cur + step)
            scenes.append((round(cur, 2), round(nxt, 2)))
            cur = nxt
    else:
        # Check for overly long scenes and split them
        refined_scenes: List[Tuple[float, float]] = []
        for t0, t1 in scenes:
            if t1 - t0 > max_len:
                cur = t0
                while cur < t1:
                    nxt = min(t1, cur + max_len)
                    refined_scenes.append((round(cur, 2), round(nxt, 2)))
                    cur = nxt
            else:
                refined_scenes.append((t0, t1))
        scenes = refined_scenes

    # Ensure last scene extends to full duration if needed
    if scenes and scenes[-1][1] < duration - 0.5:
        scenes.append((scenes[-1][1], round(duration, 2)))

    logger.info(f"Detected {len(scenes)} scenes for {video_path.name} (Duration: {duration:.1f}s)")
    return scenes
