"""Parse brand-specific style templates into structured StyleTemplate objects."""

from __future__ import annotations

from pathlib import Path

import yaml

from .models import (
    BrandAnchors,
    BrandedElements,
    FootageRules,
    MusicRules,
    OutputSpecs,
    Pacing,
    ShotPriority,
    StructureOptions,
    StyleParseError,
    StyleTemplate,
    Transitions,
)


def _rolling_glide_recap_default() -> StyleTemplate:
    """Return the built-in Rolling Glide recap style."""
    return StyleTemplate(
        name="Rolling Glide — Recap",
        purpose="Evoke belonging, joy, and 'I want to be there.' Show Rolling Glide as an inclusive, smooth, helpful skate community.",
        domain_tag="photo-video",
        brand_anchors=BrandAnchors(
            vibe="Sunset Soul — festival energy + family-reunion safety",
            analogy="The Salsa Social on Wheels",
            core_words=["Flow", "Vibe", "Connect", "Safe Space"],
        ),
        footage_rules=FootageRules(
            source="event_folder",
            preferred_format="vertical_9_16",
            log_default=True,
            graded_markers=["exports", "graded"],
        ),
        shot_priority=ShotPriority(
            social_joy_pct=75.0,
            technical_connection_pct=25.0,
            avoid_notes=[
                "falls",
                "embarrassment",
                "anything that makes someone look bad",
            ],
        ),
        pacing=Pacing(
            target_length_seconds=30.0,
            min_clip_length_seconds=0.5,
            max_clip_length_seconds=4.0,
            default_clip_length_seconds=2.0,
            follow_music=True,
            cuts_on_beats=True,
            default_bpm=90.0,
            slow_motion_rule="used on beat, often for spins or peak moments, then transition out. Often used as the final shot.",
            final_shot_slow_motion=True,
        ),
        structure=StructureOptions(
            default_structure="chronological",
            allowed_structures=[
                "chronological",
                "wide_close_wide_arc",
                "peak_first",
                "energy_montage",
            ],
        ),
        transitions=Transitions(
            common=["hard_cut", "crossfade"],
            effects=["light_leaks", "lens_flares"],
            speed_ramps=True,
        ),
        branded_elements=BrandedElements(
            persistent_logo=True,
            logo_position="bottom_right",
            intro_outro=False,
            text=False,
            optional_cta="Come skate with us",
        ),
        music_rules=MusicRules(
            platform_first=True,
            artlist_genres=["Neo-Soul", "R&B"],
            upbeat_fallback="Nuala bounce style",
            vocals_allowed=True,
        ),
        output_specs=OutputSpecs(
            format="vertical_9_16",
            min_resolution=(1080, 1920),
            platforms=["Instagram Reel", "TikTok"],
            fallback_format="Story",
        ),
    )


def parse_style_file(path: Path | str) -> StyleTemplate:
    """Parse a style file into a StyleTemplate.

    Supports:
      - YAML files (``.yaml`` / ``.yml``) containing a full StyleTemplate.
      - Markdown files (``.md``) with a YAML frontmatter block.
      - Unknown / unsupported files fall back to the Rolling Glide recap default
        and attach the raw file contents to ``raw_metadata``.
    """
    file_path = Path(path).resolve()
    if not file_path.exists():
        raise StyleParseError(f"Style file not found: {file_path}")

    suffix = file_path.suffix.lower()
    raw_text = file_path.read_text()

    if suffix in (".yaml", ".yml"):
        return _parse_yaml_text(raw_text)

    if suffix == ".md":
        return _parse_markdown_text(raw_text)

    # Fallback: return the default style with the original text preserved.
    style = _rolling_glide_recap_default()
    style.raw_metadata["unparsed_file"] = str(file_path)
    style.raw_metadata["unparsed_text"] = raw_text
    return style


def _parse_yaml_text(text: str) -> StyleTemplate:
    """Parse a YAML string into a StyleTemplate."""
    try:
        data = yaml.safe_load(text) or {}
    except yaml.YAMLError as exc:
        raise StyleParseError(f"Invalid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise StyleParseError("Style YAML must be a mapping at the top level")
    return StyleTemplate.model_validate(data)


def _parse_markdown_text(text: str) -> StyleTemplate:
    """Parse a Markdown file with optional YAML frontmatter."""
    stripped = text.strip()
    if stripped.startswith("---"):
        parts = stripped.split("---", 2)
        if len(parts) >= 3:
            return _parse_yaml_text(parts[1])
    # No frontmatter: fall back to default style with raw text stored.
    style = _rolling_glide_recap_default()
    style.raw_metadata["unparsed_text"] = text
    return style


def get_default_style(style_name: str = "rolling-glide-recap") -> StyleTemplate:
    """Return a built-in style template by name.

    Currently supported: ``rolling-glide-recap``.
    """
    if style_name == "rolling-glide-recap":
        return _rolling_glide_recap_default()
    raise StyleParseError(f"Unknown default style: {style_name}")
