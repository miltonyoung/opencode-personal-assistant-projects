"""Data models for the editor pipeline."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field

from video_editor.ingest.models import Clip


class SegmentType(str, Enum):
    """What kind of content a segment contributes to the edit."""

    SOCIAL_JOY = "social_joy"
    TECHNICAL_CONNECTION = "technical_connection"
    PEAK_MOMENT = "peak_moment"
    OPENING = "opening"
    CLOSING = "closing"
    FILLER = "filler"


class Segment(BaseModel):
    """A selected sub-clip from a source Clip, ready to be placed on the timeline."""

    segment_id: str
    clip: Clip
    source_start_seconds: float = Field(ge=0.0)
    source_end_seconds: float = Field(gt=0.0)
    segment_type: SegmentType
    notes: str | None = None

    @property
    def duration_seconds(self) -> float:
        return self.source_end_seconds - self.source_start_seconds


class CutDecision(BaseModel):
    """A single cut/placement decision on the edit timeline."""

    segment: Segment
    timeline_start_seconds: float = Field(ge=0.0)
    timeline_end_seconds: float = Field(ge=0.0)
    speed: float = Field(default=1.0, ge=0.25, le=4.0)
    is_slow_motion: bool = False
    transition_in: str = "hard_cut"
    transition_out: str = "hard_cut"


class MusicSelection(BaseModel):
    """A selected music track plus the chosen in/out points for the edit."""

    absolute_path: str
    relative_path: str
    title: str | None = None
    artist: str | None = None
    duration_seconds: float
    edit_start_seconds: float = 0.0
    edit_end_seconds: float
    bpm: float | None = None
    mood: str | None = None


class EditDecisionList(BaseModel):
    """The complete edit plan produced by the editor."""

    source_path: str
    style_template_path: str | None = None
    target_duration_seconds: float
    cuts: list[CutDecision] = Field(default_factory=list)
    music: MusicSelection | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0"

    @property
    def duration_seconds(self) -> float:
        if not self.cuts:
            return 0.0
        return max(c.timeline_end_seconds for c in self.cuts)

    @property
    def segment_type_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for cut in self.cuts:
            key = cut.segment.segment_type.value
            counts[key] = counts.get(key, 0) + 1
        return counts

    def save(self, path: Path | str) -> None:
        Path(path).write_text(self.model_dump_json(indent=2))

    @classmethod
    def load(cls, path: Path | str) -> EditDecisionList:
        return cls.model_validate_json(Path(path).read_text())
