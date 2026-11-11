"""Main editor orchestrator: apply a style template to a ClipIndex -> EDL."""

from __future__ import annotations

from video_editor.ingest.models import ClipIndex
from video_editor.style.models import StyleTemplate

from .cutter import build_cut_decisions
from .models import EditDecisionList, MusicSelection
from .selector import select_segments
from .sequencer import sequence_segments


def apply_style(
    index: ClipIndex,
    style: StyleTemplate,
    *,
    music: MusicSelection | None = None,
    structure: str | None = None,
    seed: int | None = None,
) -> EditDecisionList:
    """Apply *style* to *index* and return an EditDecisionList.

    Args:
        index: The populated ClipIndex from the ingest step.
        style: The brand style template.
        music: Optional pre-selected music. If omitted, the edit is built to
            the style's target duration and the music slot is left empty for
            the sound designer to fill.
        structure: Override the style's default structure.
        seed: Optional seed for deterministic scoring.
    """
    structure = structure or style.structure.default_structure

    segments = select_segments(index, style, seed=seed)
    ordered = sequence_segments(segments, structure=structure)

    music_duration = (
        music.edit_end_seconds - music.edit_start_seconds if music else None
    )
    cuts = build_cut_decisions(
        ordered,
        style,
        music_duration_seconds=music_duration,
        bpm=music.bpm if music else None,
        seed=seed,
    )

    return EditDecisionList(
        source_path=index.source_path,
        style_template_path=style.raw_metadata.get("unparsed_file"),
        target_duration_seconds=style.pacing.target_length_seconds,
        cuts=cuts,
        music=music,
    )
