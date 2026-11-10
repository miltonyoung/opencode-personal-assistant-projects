"""Data models for the video ingestion pipeline."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class ClipClassification(str, Enum):
    """How the clip should be treated for color."""

    LOG = "log"
    GRADED = "graded"


class Clip(BaseModel):
    """A single source video clip discovered by the ingestion pipeline."""

    relative_path: str
    absolute_path: str
    filename: str
    classification: ClipClassification = ClipClassification.LOG
    duration_seconds: float = Field(ge=0.0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: float = Field(gt=0.0)
    codec: str
    pixel_format: str | None = None
    bitrate_bps: int | None = None
    rotation: int = 0
    has_video_stream: bool = True
    probe_metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_vertical(self) -> bool:
        """Return True if the clip is portrait/vertical orientation."""
        effective_rotation = self.rotation % 360
        if effective_rotation in (90, 270):
            return self.width > self.height
        return self.height > self.width

    @property
    def aspect_ratio(self) -> float:
        effective_rotation = self.rotation % 360
        if effective_rotation in (90, 270):
            return self.height / self.width
        return self.width / self.height


class ClipIndex(BaseModel):
    """A snapshot of all clips discovered in a source folder."""

    source_path: str
    clips: list[Clip] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0"

    @property
    def log_clips(self) -> list[Clip]:
        return [c for c in self.clips if c.classification == ClipClassification.LOG]

    @property
    def graded_clips(self) -> list[Clip]:
        return [c for c in self.clips if c.classification == ClipClassification.GRADED]

    @property
    def total_duration_seconds(self) -> float:
        return sum(c.duration_seconds for c in self.clips)

    @property
    def vertical_clips(self) -> list[Clip]:
        return [c for c in self.clips if c.is_vertical]

    def save(self, path: Path | str) -> None:
        Path(path).write_text(self.model_dump_json(indent=2))

    @classmethod
    def load(cls, path: Path | str) -> ClipIndex:
        return cls.model_validate_json(Path(path).read_text())
