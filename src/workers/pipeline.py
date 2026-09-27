"""End-to-end multimodal video processing pipeline."""
import traceback
from pathlib import Path
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils.logger import logger
from src.utils.storage import storage_manager
from src.db.repository import VideoRepository
from src.ingestion.ffmpeg_utils import probe_video, extract_audio_16k_mono
from src.perception.scenes import detect_scenes
from src.perception.keyframes import sample_keyframes_for_scenes
from src.perception.asr import asr_transcriber
from src.perception.diarization import assign_speaker_labels
from src.perception.captioner import frame_captioner
from src.perception.ocr import video_ocr
from src.perception.detector import video_detector
from src.perception.audio_events import detect_audio_events
from src.fusion.align import align_transcript_to_scenes
from src.fusion.moments import build_moment_objects
from src.fusion.summarizer import hierarchical_summarizer
from src.indexing.embedder import embedder
from src.indexing.vector_store import vector_store
from src.indexing.keyword_index import keyword_index
from src.clips.clipper import video_clipper

async def process_video_pipeline(video_id: str, session: AsyncSession) -> None:
    """
    Executes the full multimodal pipeline on the given video:
    Ingestion -> Audio/Scenes -> ASR/Diarization -> Keyframes/VLM/OCR -> Fusion -> Indexing -> Chapters/Highlights.
    """
    repo = VideoRepository(session)
    video = await repo.get_video(video_id)
    if not video:
        logger.error(f"Video {video_id} not found in database.")
        return

    video_path = Path(video.filepath)
    if not video_path.exists():
        await repo.update_video_status(video_id, "failed", "validation", 0, "Video file not found on disk.")
        return

    try:
        # Stage 1: Validation & Probe (10%)
        logger.info(f"[{video_id}] Starting Stage 1: Validation and Probing...")
        await repo.update_video_status(video_id, "processing", "probing", 10)
        meta = probe_video(video_path)
        await repo.update_video_metadata(
            video_id=video_id,
            duration=meta["duration"],
            fps=meta["fps"],
            width=meta["width"],
            height=meta["height"],
        )

        # Stage 2: Audio Extraction (20%)
        logger.info(f"[{video_id}] Starting Stage 2: Audio Extraction...")
        await repo.update_video_status(video_id, "processing", "audio_extraction", 20)
        audio_path = storage_manager.get_audio_path(video_id)
        extract_audio_16k_mono(video_path, audio_path)

        # Stage 3: Scene Detection (35%)
        logger.info(f"[{video_id}] Starting Stage 3: Scene Detection...")
        await repo.update_video_status(video_id, "processing", "scene_detection", 35)
        scenes = detect_scenes(video_path)

        # Stage 4: ASR & Diarization (50%)
        logger.info(f"[{video_id}] Starting Stage 4: ASR Transcription & Diarization...")
        await repo.update_video_status(video_id, "processing", "transcription", 50)
        raw_transcript = asr_transcriber.transcribe(audio_path)
        transcript_segments = assign_speaker_labels(audio_path, raw_transcript)

        # Stage 5: Keyframes, Captioning, OCR, Detections (65%)
        logger.info(f"[{video_id}] Starting Stage 5: Keyframe Extraction & Multimodal Perception...")
        await repo.update_video_status(video_id, "processing", "visual_perception", 65)
        frames_dir = storage_manager.get_video_frames_dir(video_id)
        scene_keyframes = sample_keyframes_for_scenes(video_path, scenes, frames_dir, video_id)

        scene_captions = {}
        scene_ocr = {}
        scene_detections = {}
        scene_audio_events = {}

        for idx, (t0, t1) in enumerate(scenes):
            kfs = scene_keyframes.get(idx, [])
            # Caption primary keyframe
            cap = ""
            if kfs:
                cap = await frame_captioner.caption_frame(kfs[0])
            scene_captions[idx] = cap

            # OCR
            ocr_text = video_ocr.extract_text_for_keyframes(kfs)
            scene_ocr[idx] = ocr_text

            # Objects & Actions
            detections = video_detector.detect_objects_and_actions(kfs, caption=cap, ocr_text=ocr_text)
            scene_detections[idx] = detections

            # Audio events
            events = detect_audio_events(audio_path, t0, t1)
            scene_audio_events[idx] = events

        # Stage 6: Fusion & Moment Construction (75%)
        logger.info(f"[{video_id}] Starting Stage 6: Fusion & Moment Alignment...")
        await repo.update_video_status(video_id, "processing", "fusion", 75)
        aligned_speech = align_transcript_to_scenes(scenes, transcript_segments)
        moments_data = build_moment_objects(
            video_id=video_id,
            scenes=scenes,
            aligned_speech=aligned_speech,
            scene_keyframes=scene_keyframes,
            scene_captions=scene_captions,
            scene_ocr=scene_ocr,
            scene_detections=scene_detections,
            scene_audio_events=scene_audio_events,
        )
        await repo.create_moments(moments_data)

        # Stage 7: Indexing into Qdrant & BM25 (85%)
        logger.info(f"[{video_id}] Starting Stage 7: Multimodal Indexing...")
        await repo.update_video_status(video_id, "processing", "indexing", 85)
        text_points = []
        visual_points = []

        for m in moments_data:
            # Composite text representation
            text_corpus = f"{m['transcript']} {m['caption']} {' '.join(m['ocr_text'])}"
            t_vec = embedder.embed_text(text_corpus).tolist()
            text_points.append({
                "id": abs(hash(m["id"])) % (10**12),
                "vector": t_vec,
                "payload": m
            })

            # Visual representation
            kfs = m.get("keyframes", [])
            if kfs:
                v_vec = embedder.embed_image(Path(kfs[0])).tolist()
                visual_points.append({
                    "id": (abs(hash(m["id"])) + 1) % (10**12),
                    "vector": v_vec,
                    "payload": m
                })

        vector_store.upsert_moments_text(text_points)
        vector_store.upsert_moments_visual(visual_points)
        keyword_index.build_index(moments_data)

        # Stage 8: Summarization & Highlights (95%)
        logger.info(f"[{video_id}] Starting Stage 8: Summarization & Highlights...")
        await repo.update_video_status(video_id, "processing", "summaries", 95)
        summary_result = await hierarchical_summarizer.summarize_video(video_id, moments_data)
        await repo.update_video_summaries(
            video_id=video_id,
            summary=summary_result["summary"],
            summary_short=summary_result["summary_short"],
        )
        if summary_result["chapters"]:
            await repo.create_chapters(summary_result["chapters"])

        # Detect and extract highlights
        highlights = video_clipper.detect_highlights(video_path, moments_data, top_n=5)
        if highlights:
            await repo.create_highlights(highlights)

        # Completion (100%)
        logger.info(f"[{video_id}] Pipeline completed successfully!")
        await repo.update_video_status(video_id, "ready", "completed", 100)

    except Exception as e:
        err = f"{e}\n{traceback.format_exc()}"
        logger.error(f"[{video_id}] Pipeline failed: {err}")
        await repo.update_video_status(video_id, "failed", "error", 0, str(e))
