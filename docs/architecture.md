# Multimodal Video Understanding System - Architecture & Design

This document details the production architecture, component pipelines, data models, indexing strategies, and agentic workflows implemented in the **Multimodal Video Understanding System**.

---

## 1. High-Level Architecture

The system enables users to query long videos using natural language and receive grounded answers backed by exact timestamp citations, slide OCR, and keyframe visual evidence.

```mermaid
flowchart TD
    VideoInput["Video Upload / Direct URL"] --> Ingest["Ingestion & Validation (FFmpeg)"]
    Ingest --> AudioTrack["Audio Track (16kHz PCM WAV)"]
    Ingest --> VisualTrack["Video Track (PySceneDetect / OpenCV)"]

    AudioTrack --> ASR["ASR Transcription (Whisper / faster-whisper)"]
    AudioTrack --> Diarization["Speaker Diarization (pyannote / Turn Clustering)"]
    AudioTrack --> AudioEvents["Audio Energy & Event Classifier"]

    VisualTrack --> Scenes["Scene Boundary Segmentation"]
    Scenes --> Keyframes["Adaptive Keyframe Sampling & pHash Dedup"]
    Keyframes --> VLM["VLM Captioning (Gemini / GPT-4o / Heuristic)"]
    Keyframes --> OCR["OCR Text Extraction (EasyOCR / Slides)"]
    Keyframes --> Detections["Object & Action Detection"]

    ASR --> Fusion["Fusion & Structuring Layer"]
    Diarization --> Fusion
    AudioEvents --> Fusion
    VLM --> Fusion
    OCR --> Fusion
    Detections --> Fusion

    Fusion --> Moments["Multimodal Moment Objects (Timeline)"]
    Moments --> Chapters["Hierarchical Summarizer (Moment -> Chapter -> Video)"]
    Moments --> Highlights["Highlight Detector & FFmpeg Clipper"]

    Moments --> Embeddings["Multimodal Embedder (SigLIP / MiniLM)"]
    Embeddings --> Qdrant["Qdrant Vector DB (Visual & Text Collections)"]
    Moments --> BM25["BM25 Keyword Index (Exact Words & Numbers)"]

    UserQuery["User Natural Language Query"] --> Agent["Agentic Query Router"]
    Agent --> Hybrid["Hybrid Retriever (BM25 + Dense Vectors + RRF)"]
    Qdrant --> Hybrid
    BM25 --> Hybrid
    Hybrid --> Reranker["Cross-Modal Reranker"]
    Reranker --> Evidence["Evidence Assembler (Text + Keyframes + Timestamps)"]
    Evidence --> Reasoner["VLM / LLM Reasoner"]
    Reasoner --> Verifier["Grounding Verifier"]
    Verifier --> Answer["Grounded Answer + Click-to-Seek Citations"]
```

---

## 2. Ingestion & Preprocessing

- **FFprobe Inspection**: Inspects container formats, video stream codecs, resolution, frame rate, duration, and audio stream properties.
- **Audio Normalization**: Normalizes audio into 16kHz mono 16-bit PCM WAV, the standard input format for Whisper and acoustic models.
- **Subclip Extraction**: Fast, stream-copy or ultrafast H.264/AAC transcoding with `-movflags +faststart` for progressive playback in modern browsers.

---

## 3. Perception Track

### 3.1 Scene Detection & Adaptive Keyframes
- **PySceneDetect**: Uses `AdaptiveDetector` with dynamic thresholding to detect scene cuts and slide transitions.
- **Adaptive Keyframe Selection**:
  - Scenes under 3s: Extracts the median frame.
  - Scenes between 3s and 8s: Samples at 30% and 70% duration.
  - Scenes over 8s: Samples at 20%, 50%, and 80% duration.
- **Perceptual Hash Deduplication**: Computes 64-bit image perceptual hashes (`pHash`) and discards frames with Hamming distance $\le 6$, eliminating redundant static slides.

### 3.2 Speech Transcription & Diarization
- **Whisper Engine**: Generates word-level and segment-level timestamps.
- **Speaker Diarization**: Tags speaker turns (`SPEAKER_00`, `SPEAKER_01`) to support queries like *"What did the second speaker say about revenue?"*.

### 3.3 Visual Comprehension & OCR
- **VLM Captioning**: Analyzes visual keyframes for physical setting, participants, gestures, and diagrams.
- **Slide OCR**: Captures slide titles, financial numbers, code blocks, and diagrams.

---

## 4. Fusion & Indexing

Each scene is synthesized into a unified `Moment`:

```json
{
  "id": "v_001_m_004",
  "video_id": "v_001",
  "t_start": 45.2,
  "t_end": 62.8,
  "transcript": "Our cloud infrastructure migration concluded this quarter...",
  "speakers": ["SPEAKER_00"],
  "caption": "A presenter stands beside a cloud architecture diagram.",
  "ocr_text": ["Cloud Migration", "Kubernetes", "99.99% SLA"],
  "objects": ["screen", "laptop", "person"],
  "actions": ["presenting", "explaining"],
  "keyframes": ["frames/v_001/000045_20.jpg"],
  "primary_thumbnail": "frames/v_001/000045_20.jpg"
}
```

### Hybrid Retrieval & Reciprocal Rank Fusion (RRF)
Search queries are evaluated simultaneously against:
1. **BM25 Lexical Index**: Token matches on transcript, OCR, and captions (handles exact names, numbers, acronyms).
2. **Dense Text Vectors**: Semantic similarity across transcripts and scene descriptions.
3. **Visual Vectors**: Cross-modal alignment of query text against keyframe embeddings.

RRF Formula:
$$RRF(d) = \sum_{r \in R} \frac{w_r}{k + \text{rank}(r, d)}$$
where $k = 60$ and $w_r$ applies domain weights.

---

## 5. Agentic Video QA Flow

1. **Router**: Classifies intent (`factual`, `visual_detail`, `temporal`, `counting`, `summary`, `localization`) and parses time ranges (e.g., *"in the first 5 minutes"*).
2. **Hybrid Retriever**: Retrieves candidate moments with RRF and temporal bounds.
3. **Reranker**: Re-scores top candidates using lexical overlap and modal relevance.
4. **Evidence Assembler**: Formats timestamped speech quotes, OCR text, and keyframe paths into an evidence packet.
5. **Reasoner**: Produces direct answer strictly citing evidence moments.
6. **Verifier**: Validates that all assertions correspond to cited video intervals.

---

## 6. Frontend Explorer UI

Built with React 18, Vite, and Tailwind CSS:
- **Interactive Player**: Custom controls and click-to-seek synchronization.
- **Multimodal Timeline**: Chapter segments, highlight markers, and playback scrubber.
- **Synchronized Transcript**: Highlights the spoken line in real time and scrolls automatically.
- **Agentic Chat Panel**: Displays answers with clickable citation chips that seek video immediately.
- **Highlights Drawer**: Chapter navigation and instant subclip creation.
