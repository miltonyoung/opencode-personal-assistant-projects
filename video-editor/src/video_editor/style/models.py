"""Structured models for brand-specific video style templates."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class BrandAnchors(BaseModel):
    """Emotional and brand-level anchors for a style."""

    vibe: str | None = None
    analogy: str | None = None
    core_words: list[str] = Field(default_factory=list)


class FootageRules(BaseModel):
    """How source footage should be interpreted."""

    source: str = "event_folder"
    preferred_format: str = "vertical_9_16"
    log_default: bool = True
    log_markers: list[str] = Field(default_factory=list)
    graded_markers: list[str] = Field(default_factory=lambda: ["exports", "graded"])


class ShotPriority(BaseModel):
    """Rules for selecting which clips and moments to use."""

    social_joy_pct: float = Field(default=75.0, ge=0.0, le=100.0)
    technical_connection_pct: float = Field(default=25.0, ge=0.0, le=100.0)
    avoid_notes: list[str] = Field(default_factory=list)


class Pacing(BaseModel):
    """Timing, rhythm, and clip-length rules."""

    target_length_seconds: float = 30.0
    min_clip_length_seconds: float = 0.5
    max_clip_length_seconds: float = 4.0
    default_clip_length_seconds: float = 2.0
    follow_music: bool = True
    cuts_on_beats: bool = True
    default_bpm: float = 90.0
    slow_motion_rule: str = "used on beat, often for spins or peak moments, then transition out. Often used as the final shot."
    final_shot_slow_motion: bool = True


class StructureOptions(BaseModel):
    """Allowed edit structures."""

    default_structure: str = "chronological"
    allowed_structures: list[str] = Field(
        default_factory=lambda: [
            "chronological",
            "wide_close_wide_arc",
            "peak_first",
            "energy_montage",
        ]
    )


class Transitions(BaseModel):
    """Transition and effect preferences."""

    common: list[str] = Field(default_factory=lambda: ["hard_cut", "crossfade"])
    effects: list[str] = Field(default_factory=list)
    speed_ramps: bool = False


class BrandedElements(BaseModel):
    """Persistent overlays and text."""

    persistent_logo: bool = True
    logo_position: str = "bottom_right"
    intro_outro: bool = False
    text: bool = False
    optional_cta: str | None = None


class MusicRules(BaseModel):
    """How music should be selected and used."""

    platform_first: bool = True
    artlist_genres: list[str] = Field(default_factory=lambda: ["Neo-Soul", "R&B"])
    upbeat_fallback: str | None = None
    vocals_allowed: bool = True


class OutputSpecs(BaseModel):
    """Export and platform specifications."""

    format: str = "vertical_9_16"
    min_resolution: tuple[int, int] = (1080, 1920)
    fps: int = 30
    platforms: list[str] = Field(default_factory=lambda: ["Instagram Reel", "TikTok"])
    fallback_format: str | None = "Story"


class StyleTemplate(BaseModel):
    """A complete brand-specific style template for the generic engine."""

    name: str
    purpose: str | None = None
    domain_tag: str | None = None
    brand_anchors: BrandAnchors = Field(default_factory=BrandAnchors)
    footage_rules: FootageRules = Field(default_factory=FootageRules)
    shot_priority: ShotPriority = Field(default_factory=ShotPriority)
    pacing: Pacing = Field(default_factory=Pacing)
    structure: StructureOptions = Field(default_factory=StructureOptions)
    transitions: Transitions = Field(default_factory=Transitions)
    branded_elements: BrandedElements = Field(default_factory=BrandedElements)
    music_rules: MusicRules = Field(default_factory=MusicRules)
    output_specs: OutputSpecs = Field(default_factory=OutputSpecs)
    raw_metadata: dict[str, Any] = Field(default_factory=dict)


class StyleParseError(ValueError):
    """Raised when a style template cannot be parsed."""
