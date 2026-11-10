"""Turn ordered segments into timed CutDecision objects on a timeline."""

from __future__ import annotations

from video_editor.style.models import StyleTemplate

from .models import CutDecision, Segment


def _beat_interval_seconds(style: StyleTemplate, bpm: float | None = None) -> float:
    """Return the beat interval to align cuts to.

    If the style says cuts should land on beats, use a quarter-note grid by
    default. If no BPM is supplied, fall back to the style default BPM.
    """
    if not style.pacing.cuts_on_beats:
        return 0.0
    effective_bpm = bpm or style.pacing.default_bpm
    return 60.0 / effective_bpm


def _snap_to_grid(value: float, grid: float) -> float:
    """Snap *value* to the nearest multiple of *grid*."""
    if grid <= 0.0:
        return value
    return round(value / grid) * grid


def _select_transition(
    segment: Segment,
    style: StyleTemplate,
    is_last: bool,
) -> tuple[str, str]:
    """Return (transition_in, transition_out) for a segment."""
    common = style.transitions.common
    default_in = common[0] if common else "hard_cut"
    default_out = common[0] if common else "hard_cut"
    if is_last:
        default_out = "fade_out" if "fade_out" in common else default_out
    return default_in, default_out


def build_cut_decisions(
    segments: list[Segment],
    style: StyleTemplate,
    *,
    music_duration_seconds: float | None = None,
    bpm: float | None = None,
) -> list[CutDecision]:
    """Convert ordered segments into CutDecisions aligned to the timeline.

    The function:
      - Cuts each segment to the style's target clip length.
      - Snaps cut points to a beat grid if the style requests it.
      - Flags the final segment as a slow-motion peak shot when enabled.
      - Stops adding cuts once the target edit duration is reached.
    """
    pacing = style.pacing
    target_duration = music_duration_seconds or pacing.target_length_seconds
    beat_interval = _beat_interval_seconds(style, bpm)
    cuts: list[CutDecision] = []
    cursor = 0.0

    for idx, segment in enumerate(segments):
        if cursor >= target_duration:
            break

        desired_duration = min(
            segment.duration_seconds,
            pacing.default_clip_length_seconds,
            target_duration - cursor,
        )

        if beat_interval > 0.0:
            desired_duration = max(
                pacing.min_clip_length_seconds,
                _snap_to_grid(desired_duration, beat_interval),
            )
            desired_duration = min(desired_duration, segment.duration_seconds)

        if desired_duration < pacing.min_clip_length_seconds:
            continue

        transition_in, transition_out = _select_transition(
            segment, style, is_last=(idx == len(segments) - 1)
        )

        is_slow_motion = (
            style.pacing.final_shot_slow_motion and idx == len(segments) - 1
        )
        speed = 0.5 if is_slow_motion else 1.0

        # Adjust timeline end for slow motion: a 2s segment played at 0.5x
        # occupies 4s on the timeline.
        timeline_duration = desired_duration / speed

        cut = CutDecision(
            segment=segment,
            timeline_start_seconds=cursor,
            timeline_end_seconds=cursor + timeline_duration,
            speed=speed,
            is_slow_motion=is_slow_motion,
            transition_in=transition_in,
            transition_out=transition_out,
        )
        cuts.append(cut)
        cursor += timeline_duration

    return cuts
