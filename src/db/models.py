"""SQLAlchemy database models for videos, moments, chapters, highlights, and jobs."""
import uuid
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import (
    Column,
    String,
    Float,
    Integer,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    Boolean,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

def generate_uuid() -> str:
    return str(uuid.uuid4())

class Video(Base):
    __tablename__ = "videos"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    title = Column(String(255), nullable=False, default="Untitled Video")
    filename = Column(String(255), nullable=False)
    filepath = Column(String(1024), nullable=False)
    duration = Column(Float, default=0.0)
    fps = Column(Float, default=0.0)
    width = Column(Integer, default=0)
    height = Column(Integer, default=0)
    file_size_bytes = Column(Integer, default=0)

    # Status tracking
    status = Column(String(50), default="uploaded")  # uploaded, processing, ready, failed
    progress_pct = Column(Integer, default=0)
    current_stage = Column(String(100), default="uploaded")
    error_message = Column(Text, nullable=True)

    # Summaries
    summary = Column(Text, nullable=True)
    summary_short = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    moments = relationship("Moment", back_populates="video", cascade="all, delete-orphan", order_by="Moment.moment_index")
    chapters = relationship("Chapter", back_populates="video", cascade="all, delete-orphan", order_by="Chapter.chapter_index")
    highlights = relationship("Highlight", back_populates="video", cascade="all, delete-orphan", order_by="Highlight.t_start")
    jobs = relationship("Job", back_populates="video", cascade="all, delete-orphan")

class Moment(Base):
    __tablename__ = "moments"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    video_id = Column(String(36), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True)
    moment_index = Column(Integer, nullable=False, default=0)
    t_start = Column(Float, nullable=False)
    t_end = Column(Float, nullable=False)

    # Multimodal annotations
    transcript = Column(Text, default="")
    speakers = Column(JSON, default=list)  # list of speaker tags
    caption = Column(Text, default="")     # VLM scene description
    ocr_text = Column(JSON, default=list)  # list of detected strings
    objects = Column(JSON, default=list)   # list of detected objects
    actions = Column(JSON, default=list)   # list of detected actions
    audio_events = Column(JSON, default=list) # speech, music, applause, etc.

    # Media references
    keyframes = Column(JSON, default=list) # list of relative keyframe paths
    primary_thumbnail = Column(String(512), nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    video = relationship("Video", back_populates="moments")

class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    video_id = Column(String(36), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True)
    chapter_index = Column(Integer, nullable=False, default=0)
    t_start = Column(Float, nullable=False)
    t_end = Column(Float, nullable=False)
    title = Column(String(255), nullable=False)
    summary = Column(Text, default="")
    thumbnail = Column(String(512), nullable=True)

    video = relationship("Video", back_populates="chapters")

class Highlight(Base):
    __tablename__ = "highlights"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    video_id = Column(String(36), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True)
    t_start = Column(Float, nullable=False)
    t_end = Column(Float, nullable=False)
    score = Column(Float, default=0.0)
    reason = Column(String(512), default="")
    clip_path = Column(String(512), nullable=True)

    video = relationship("Video", back_populates="highlights")

class Job(Base):
    __tablename__ = "jobs"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    video_id = Column(String(36), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, index=True)
    stage = Column(String(100), default="queued")
    status = Column(String(50), default="pending")  # pending, in_progress, completed, failed
    progress_pct = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    video = relationship("Video", back_populates="jobs")
