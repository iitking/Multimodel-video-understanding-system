"""FFmpeg utilities for media probing, audio extraction, frame sampling, and clip cutting."""
import json
import subprocess
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
from src.utils.logger import logger

class FFmpegError(Exception):
    pass

def check_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

def probe_video(video_path: Path) -> Dict[str, Any]:
    """Runs ffprobe on the video file to inspect streams and metadata."""
    if not Path(video_path).exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(video_path)
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(proc.stdout)
    except subprocess.CalledProcessError as e:
        raise FFmpegError(f"ffprobe failed: {e.stderr}") from e
    except Exception as e:
        raise FFmpegError(f"Failed to parse ffprobe output: {e}") from e

    format_info = data.get("format", {})
    streams = data.get("streams", [])

    duration = float(format_info.get("duration", 0.0))
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    fps = 25.0
    width = 0
    height = 0
    video_codec = None

    if video_stream:
        width = int(video_stream.get("width", 0))
        height = int(video_stream.get("height", 0))
        video_codec = video_stream.get("codec_name")
        # Parse r_frame_rate e.g. "30/1" or "30000/1001"
        r_fps = video_stream.get("r_frame_rate", "25/1")
        try:
            if "/" in r_fps:
                num, den = r_fps.split("/")
                fps = float(num) / max(float(den), 1.0)
            else:
                fps = float(r_fps)
        except Exception:
            fps = 25.0

        if duration == 0.0 and "duration" in video_stream:
            duration = float(video_stream["duration"])

    return {
        "duration": duration,
        "fps": round(fps, 2),
        "width": width,
        "height": height,
        "video_codec": video_codec,
        "has_audio": audio_stream is not None,
        "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
        "size_bytes": int(format_info.get("size", 0)),
        "bit_rate": int(format_info.get("bit_rate", 0)) if format_info.get("bit_rate") else None,
    }

def extract_audio_16k_mono(video_path: Path, output_audio_path: Path) -> Path:
    """Extracts audio to mono 16kHz 16-bit PCM WAV for ASR."""
    output_audio_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(output_audio_path)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        # If video has no audio track, create a short silent WAV so downstream doesn't crash
        logger.warning(f"Audio extraction failed (possibly silent video), generating silence: {res.stderr}")
        return generate_silent_wav(output_audio_path, duration_sec=5.0)
    return output_audio_path

def generate_silent_wav(output_audio_path: Path, duration_sec: float = 5.0) -> Path:
    """Generates a silent 16kHz WAV file."""
    output_audio_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-f", "lavfi",
        "-i", f"anullsrc=r=16000:cl=mono",
        "-t", str(duration_sec),
        "-c:a", "pcm_s16le",
        str(output_audio_path)
    ]
    subprocess.run(cmd, capture_output=True, check=True)
    return output_audio_path

def extract_frame_at_timestamp(video_path: Path, timestamp_sec: float, output_frame_path: Path) -> bool:
    """Extracts a single frame at the given timestamp."""
    output_frame_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-ss", str(max(0.0, timestamp_sec)),
        "-i", str(video_path),
        "-frames:v", "1",
        "-q:v", "2",
        str(output_frame_path)
    ]
    res = subprocess.run(cmd, capture_output=True)
    return res.returncode == 0 and output_frame_path.exists()

def extract_clip(video_path: Path, start_sec: float, end_sec: float, output_clip_path: Path) -> Path:
    """Extracts a subclip from start_sec to end_sec in web-compatible H.264/AAC MP4 format."""
    output_clip_path.parent.mkdir(parents=True, exist_ok=True)
    duration = max(0.5, end_sec - start_sec)
    cmd = [
        "ffmpeg",
        "-y",
        "-ss", str(start_sec),
        "-i", str(video_path),
        "-t", str(duration),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_clip_path)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise FFmpegError(f"Clip extraction failed: {res.stderr}")
    return output_clip_path

def compute_audio_waveform(audio_path: Path, num_points: int = 100) -> List[float]:
    """Reads WAV and computes normalized RMS energy array for timeline display."""
    import wave
    if not audio_path.exists():
        return [0.0] * num_points
    try:
        with wave.open(str(audio_path), "rb") as wf:
            n_frames = wf.getnframes()
            if n_frames == 0:
                return [0.0] * num_points
            frames = wf.readframes(n_frames)
            data = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
            if len(data) == 0:
                return [0.0] * num_points

            # Split into num_points bins and compute RMS
            chunk_size = max(1, len(data) // num_points)
            rms_vals = []
            for i in range(num_points):
                chunk = data[i * chunk_size : (i + 1) * chunk_size]
                if len(chunk) > 0:
                    val = float(np.sqrt(np.mean(chunk**2)))
                else:
                    val = 0.0
                rms_vals.append(val)

            # Normalize to 0.0 - 1.0
            max_val = max(rms_vals) if rms_vals else 1.0
            if max_val > 0:
                return [round(v / max_val, 3) for v in rms_vals]
            return [0.0] * num_points
    except Exception as e:
        logger.warning(f"Error computing audio waveform: {e}")
        return [0.0] * num_points
