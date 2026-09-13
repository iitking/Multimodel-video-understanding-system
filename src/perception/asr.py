"""Automatic Speech Recognition (ASR) with word and segment timestamps."""
from pathlib import Path
from typing import List, Dict, Any, Optional
from src.utils.logger import logger
from src.utils.config import pipeline_config, settings

class ASRTranscriber:
    def __init__(self):
        self.cfg = pipeline_config.get("perception", {}).get("asr", {})
        self.model_size = self.cfg.get("model_size", "base")
        self.model = None
        self._init_model()

    def _init_model(self):
        try:
            from faster_whisper import WhisperModel
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
            compute_type = "float16" if device == "cuda" else "int8"
            whisper_root = Path("./data/models/whisper").resolve()
            whisper_root.mkdir(parents=True, exist_ok=True)
            logger.info(f"Loading faster-whisper model '{self.model_size}' on {device} ({compute_type}) at {whisper_root}...")
            self.model = WhisperModel(
                self.model_size,
                device=device,
                compute_type=compute_type,
                download_root=str(whisper_root)
            )
        except ImportError:
            logger.info("faster-whisper not installed or unavailable; using lightweight Whisper/API fallback.")
            self.model = None
        except Exception as e:
            logger.warning(f"Could not load faster-whisper: {e}")
            self.model = None

    def transcribe(self, audio_path: Path) -> List[Dict[str, Any]]:
        """
        Transcribes the given WAV audio file into timestamped segments.
        Returns:
            [
                {"start": 0.0, "end": 4.5, "text": "Hello world...", "speaker": "SPEAKER_00"},
                ...
            ]
        """
        if not audio_path.exists():
            logger.warning(f"Audio file does not exist: {audio_path}")
            return []

        # 1. If faster-whisper is initialized
        if self.model is not None:
            try:
                import wave
                import numpy as np

                # Read audio into 1D float32 normalized array
                with wave.open(str(audio_path), "rb") as wf:
                    n_frames = wf.getnframes()
                    raw = wf.readframes(n_frames)
                    audio_data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

                segments, info = self.model.transcribe(
                    audio_data,
                    word_timestamps=True,
                    vad_filter=True,
                )
                results: List[Dict[str, Any]] = []
                for s in segments:
                    text = s.text.strip()
                    if text:
                        results.append({
                            "start": round(s.start, 2),
                            "end": round(s.end, 2),
                            "text": text,
                            "words": [
                                {"start": round(w.start, 2), "end": round(w.end, 2), "word": w.word}
                                for w in (s.words or [])
                            ],
                            "speaker": "SPEAKER_00"
                        })
                logger.info(f"Transcribed {len(results)} segments via faster-whisper (language: {info.language})")
                return results
            except Exception as e:
                logger.warning(f"faster-whisper transcription error: {e}")

        # 2. Check OpenAI Whisper API if key is present
        if settings.openai_api_key:
            try:
                import httpx
                logger.info("Using OpenAI Whisper API for speech transcription...")
                with open(audio_path, "rb") as f:
                    resp = httpx.post(
                        "https://api.openai.com/v1/audio/transcriptions",
                        headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                        files={"file": (audio_path.name, f, "audio/wav")},
                        data={"model": "whisper-1", "response_format": "verbose_json", "timestamp_granularities": ["segment"]},
                        timeout=120.0
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    segments = data.get("segments", [])
                    results = []
                    for s in segments:
                        results.append({
                            "start": round(s.get("start", 0.0), 2),
                            "end": round(s.get("end", 0.0), 2),
                            "text": s.get("text", "").strip(),
                            "words": [],
                            "speaker": "SPEAKER_00"
                        })
                    return results
            except Exception as e:
                logger.warning(f"OpenAI Whisper API failed: {e}")

        # 3. Fallback: inspect audio duration and provide placeholder transcript if silent or offline
        logger.info("No active Whisper engine available; proceeding with empty/silent audio transcription fallback.")
        return []

asr_transcriber = ASRTranscriber()
