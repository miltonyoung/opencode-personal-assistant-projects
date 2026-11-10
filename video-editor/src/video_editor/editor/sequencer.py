"""Order selected segments into a coherent edit sequence."""

from __future__ import annotations

from .models import Segment, SegmentType


def _chronological_key(segment: Segment) -> str:
    """Stable chronological key based on source filename."""
    return segment.clip.filename


def sequence_segments(
    segments: list[Segment],
    structure: str = "chronological",
    *,
    peak_first: bool = False,
) -> list[Segment]:
    """Return *segments* ordered according to *structure*.

    Supports:
      - ``chronological``: sort by source filename.
      - ``peak_first``: move the highest-scored social-joy segment to the front.
      - ``energy_montage``: interleave social-joy and technical-connection beats.

    Other structures fall back to chronological.
    """
    if not segments:
        return []

    if structure == "chronological":
        return sorted(segments, key=_chronological_key)

    if structure == "peak_first":
        ordered = sorted(segments, key=_chronological_key)
        social = [s for s in ordered if s.segment_type == SegmentType.SOCIAL_JOY]
        if social:
            peak = social[0]
            ordered = [peak] + [s for s in ordered if s.segment_id != peak.segment_id]
        return ordered

    if structure == "energy_montage":
        social = [s for s in segments if s.segment_type == SegmentType.SOCIAL_JOY]
        technical = [
            s for s in segments if s.segment_type == SegmentType.TECHNICAL_CONNECTION
        ]
        interleaved: list[Segment] = []
        while social or technical:
            if social:
                interleaved.append(social.pop(0))
            if technical:
                interleaved.append(technical.pop(0))
        return interleaved

    return sorted(segments, key=_chronological_key)
