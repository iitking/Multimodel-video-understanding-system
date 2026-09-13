"""Audio event detection (speech, music, applause, silence) from audio properties."""
from pathlib import Path
from typing import List
import wave
import numpy as np
from src.utils.logger import logger

def detect_audio_events(audio_path: Path, t_start: float, t_end: float) -> List[str]:
    """
    Analyzes an audio slice between t_start and t_end to classify events:
    ['speech'], ['music'], ['applause'], or ['silence'].
    """
    if not audio_path.exists():
        return ["silence"]

    try:
        with wave.open(str(audio_path), "rb") as wf:
            framerate = wf.getframerate()
            n_channels = wf.getnchannels()
            start_frame = int(t_start * framerate)
            duration_frames = max(1, int((t_end - t_start) * framerate))

            wf.setpos(min(start_frame, max(0, wf.getnframes() - 1)))
            raw = wf.readframes(duration_frames)
            if not raw:
                return ["silence"]

            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
            if n_channels > 1:
                samples = samples[::n_channels]

            rms = float(np.sqrt(np.mean(samples**2)))
            if rms < 300.0:
                return ["silence"]

            # Zero crossing rate
            zero_crossings = np.nonzero(np.diff(samples > 0))[0]
            zcr = len(zero_crossings) / float(len(samples))

            events = ["speech"]
            if zcr > 0.15 and rms > 1500:
                events.append("applause_or_cheering")
            elif zcr < 0.04 and rms > 800:
                events.append("background_music")

            return events
    except Exception as e:
        logger.warning(f"Audio event detection error: {e}")
        return ["speech"]
