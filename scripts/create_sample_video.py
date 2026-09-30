"""Generates a synthetic multimodal test video with visual slides, text, and audio."""
import subprocess
import shutil
from pathlib import Path
import cv2
import numpy as np

def create_synthetic_video(output_path: Path, duration_sec: int = 15) -> Path:
    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_video = output_path.parent / "temp_silent.mp4"
    temp_audio = output_path.parent / "temp_audio.wav"

    fps = 25
    width, height = 1280, 720
    total_frames = fps * duration_sec

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(str(temp_video), fourcc, fps, (width, height))

    # 3 distinct scenes
    # Scene 1: 0 - 5s (Blue)
    # Scene 2: 5 - 10s (Teal/Green)
    # Scene 3: 10 - 15s (Purple)

    scenes_def = [
        {
            "start": 0,
            "end": 5 * fps,
            "color": (120, 50, 20), # BGR
            "title": "Multimodal Video Understanding",
            "subtitle": "FY2024 Revenue grew 40% YoY reaching $4.2M",
            "label": "Scene 1: Financial Overview"
        },
        {
            "start": 5 * fps,
            "end": 10 * fps,
            "color": (40, 110, 40),
            "title": "System Architecture",
            "subtitle": "Whisper ASR + SigLIP Vision + Qdrant Hybrid Index",
            "label": "Scene 2: Technical Deep Dive"
        },
        {
            "start": 10 * fps,
            "end": 15 * fps,
            "color": (90, 30, 90),
            "title": "Roadmap & Conclusion",
            "subtitle": "Real-time streaming agentic video QA launched",
            "label": "Scene 3: Conclusion"
        }
    ]

    for frame_idx in range(total_frames):
        scene = scenes_def[0]
        if frame_idx >= 10 * fps:
            scene = scenes_def[2]
        elif frame_idx >= 5 * fps:
            scene = scenes_def[1]

        # Draw frame
        frame = np.full((height, width, 3), scene["color"], dtype=np.uint8)

        # Draw slide card
        cv2.rectangle(frame, (100, 80), (width - 100, height - 80), (25, 25, 35), -1)
        cv2.rectangle(frame, (100, 80), (width - 100, height - 80), (100, 100, 120), 3)

        # Draw text
        cv2.putText(frame, scene["title"], (160, 200), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 255, 255), 3)
        cv2.putText(frame, scene["subtitle"], (160, 320), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (180, 220, 255), 2)
        cv2.putText(frame, scene["label"], (160, 440), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 255, 150), 2)

        # Draw timestamp counter
        cur_sec = frame_idx / fps
        cv2.putText(frame, f"Time: {cur_sec:.1f}s / {duration_sec}s", (160, 560), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 1)

        writer.write(frame)

    writer.release()

    # Generate synthetic audio tone track using FFmpeg lavfi
    cmd_audio = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"sine=frequency=440:duration={duration_sec}",
        "-ac", "1",
        "-ar", "16000",
        str(temp_audio)
    ]
    subprocess.run(cmd_audio, capture_output=True, check=True)

    # Combine video and audio into final H.264 / AAC MP4
    cmd_mux = [
        "ffmpeg", "-y",
        "-i", str(temp_video),
        "-i", str(temp_audio),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-c:a", "aac",
        "-shortest",
        str(output_path)
    ]
    subprocess.run(cmd_mux, capture_output=True, check=True)

    if temp_video.exists():
        temp_video.unlink()
    if temp_audio.exists():
        temp_audio.unlink()

    return output_path

if __name__ == "__main__":
    out = Path("data/samples/sample_lecture.mp4")
    print(f"Creating sample video at: {out}")
    create_synthetic_video(out, duration_sec=15)
    print("Sample video successfully created!")
