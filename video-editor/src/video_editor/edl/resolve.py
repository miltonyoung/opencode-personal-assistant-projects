"""Resolve-compatible EDL/timeline export for an EditDecisionList."""

from __future__ import annotations

from pathlib import Path

from video_editor.editor.models import EditDecisionList


def _frames(seconds: float, fps: float = 30.0) -> int:
    """Convert seconds to whole frames at *fps*."""
    return round(seconds * fps)


def _timecode(seconds: float, fps: float = 30.0) -> str:
    """Return an HH:MM:SS:FF timecode string at *fps*."""
    total_frames = _frames(seconds, fps)
    fps_int = round(fps)
    ff = total_frames % fps_int
    total_seconds = total_frames // fps_int
    ss = total_seconds % 60
    mm = (total_seconds // 60) % 60
    hh = total_seconds // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def export_resolve_edl(
    edl: EditDecisionList,
    output_path: Path | str,
    *,
    fps: float = 30.0,
) -> Path:
    """Write a CMX3600-style EDL for DaVinci Resolve.

    The EDL references the original source files by absolute path, so Resolve
    can relink them. Each cut is one event.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "TITLE: AI Video Editor Reference Render",
        "FCM: NON-DROP FRAME",
        "",
    ]

    for idx, cut in enumerate(edl.cuts, start=1):
        segment = cut.segment
        source_start = segment.source_start_seconds
        source_end = segment.source_end_seconds
        record_start = cut.timeline_start_seconds
        record_end = cut.timeline_end_seconds

        event_num = str(idx).zfill(3)
        lines.append(
            f"{event_num}  {segment.clip.absolute_path}  V  C  "
            f"{_timecode(source_start, fps)} {_timecode(source_end, fps)}  "
            f"{_timecode(record_start, fps)} {_timecode(record_end, fps)}"
        )
        lines.append(f"* FROM CLIP NAME: {segment.clip.filename}")
        lines.append(
            f"* COMMENT: segment_type={segment.segment_type.value}, speed={cut.speed}, slow_motion={cut.is_slow_motion}"
        )
        lines.append("")

    output_path.write_text("\n".join(lines))
    return output_path
