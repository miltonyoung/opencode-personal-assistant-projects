"""Select clips and sub-clip segments from a ClipIndex based on a style template."""

from __future__ import annotations

from video_editor.ingest.models import Clip, ClipIndex
from video_editor.style.models import StyleTemplate

from .models import Segment, SegmentType
from .scoring import score_clip


def _trim_segment(
    clip: Clip,
    segment_type: SegmentType,
    desired_duration: float,
) -> Segment:
    """Create a Segment from the best portion of a Clip.

    For the MVP we use a simple rule: take the middle portion of the clip,
    avoiding the first and last 10% where camera shake or bad framing often
    occurs. Future versions will use scene detection and motion analysis.
    """
    buffer_ratio = 0.10
    buffer_seconds = clip.duration_seconds * buffer_ratio
    available_start = buffer_seconds
    available_end = clip.duration_seconds - buffer_seconds

    if available_end - available_start < desired_duration:
        # Clip is short; use the whole buffered range.
        segment_start = available_start
        segment_end = available_end
    else:
        # Center the desired duration in the buffered range.
        mid = (available_start + available_end) / 2
        half = desired_duration / 2
        segment_start = max(available_start, mid - half)
        segment_end = min(available_end, mid + half)

    segment_id = f"{clip.filename}__{segment_type.value}"
    return Segment(
        segment_id=segment_id,
        clip=clip,
        source_start_seconds=segment_start,
        source_end_seconds=segment_end,
        segment_type=segment_type,
    )


def select_segments(
    index: ClipIndex,
    style: StyleTemplate,
    *,
    seed: int | None = None,
) -> list[Segment]:
    """Select segments from *index* according to *style*.

    The function respects the style's social_joy / technical_connection ratio
    and tries to produce enough material for the target length.
    """
    pacing = style.pacing
    shot = style.shot_priority
    usable_clips = [
        c for c in index.clips if c.duration_seconds >= pacing.min_clip_length_seconds
    ]
    if not usable_clips:
        return []

    # Sort by filename for chronological ordering as a stable base.
    usable_clips.sort(key=lambda c: c.filename)

    # Score each clip twice: once for social joy and once for technical connection.
    social_scores = [
        (clip, score_clip(clip, style, target_type="social_joy", seed=seed))
        for clip in usable_clips
    ]
    technical_scores = [
        (clip, score_clip(clip, style, target_type="technical_connection", seed=seed))
        for clip in usable_clips
    ]

    social_scores.sort(key=lambda x: x[1], reverse=True)
    technical_scores.sort(key=lambda x: x[1], reverse=True)

    # Determine counts based on the style ratio and available clips.
    total_target_segments = max(
        1,
        int(pacing.target_length_seconds / pacing.default_clip_length_seconds),
    )
    social_count = max(
        1,
        round(total_target_segments * (shot.social_joy_pct / 100.0)),
    )
    technical_count = max(
        1,
        round(total_target_segments * (shot.technical_connection_pct / 100.0)),
    )

    selected_clips: list[tuple[Clip, SegmentType]] = []
    social_used: set[str] = set()
    technical_used: set[str] = set()

    # Pick top social clips.
    for clip, _ in social_scores:
        if len(selected_clips) >= social_count:
            break
        if clip.absolute_path not in social_used:
            selected_clips.append((clip, SegmentType.SOCIAL_JOY))
            social_used.add(clip.absolute_path)
            technical_used.add(clip.absolute_path)

    # Pick top technical clips, avoiding exact duplicates where possible.
    for clip, _ in technical_scores:
        current_technical_count = len(
            [
                seg_clip
                for seg_clip, t in selected_clips
                if t == SegmentType.TECHNICAL_CONNECTION
            ]
        )
        if current_technical_count >= technical_count:
            break
        if clip.absolute_path not in technical_used:
            selected_clips.append((clip, SegmentType.TECHNICAL_CONNECTION))
            technical_used.add(clip.absolute_path)

    # If we still need more material, fill from remaining social clips.
    remaining_social = [
        c for c, _ in social_scores if c.absolute_path not in social_used
    ]
    for clip in remaining_social:
        if (
            len(selected_clips) * pacing.default_clip_length_seconds
            >= pacing.target_length_seconds
        ):
            break
        selected_clips.append((clip, SegmentType.SOCIAL_JOY))

    # Build segments.
    segments: list[Segment] = []
    for clip, seg_type in selected_clips:
        segments.append(
            _trim_segment(clip, seg_type, pacing.default_clip_length_seconds)
        )

    return segments
