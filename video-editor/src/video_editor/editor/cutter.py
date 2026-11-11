"""Turn ordered segments into timed CutDecision objects on a timeline."""

from __future__ import annotations

import random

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


def _vary_clip_duration(
    base_duration: float,
    min_duration: float,
    max_duration: float,
    beat_interval: float,
    seed: int | None = None,
) -> float:
    """Return a varied clip duration that still lands on the beat grid.

    Picks a multiple of the beat interval (1x, 2x, or 4x the beat) so cuts
    stay rhythmically aligned but feel less repetitive.
    """
    rng = random.Random(seed)
    # Candidate lengths in beat units that stay within bounds.
    candidates = []
    for beats in (1, 2, 4):
        candidate = beat_interval * beats
        if candidate >= min_duration and candidate <= max_duration:
            candidates.append(candidate)
    if not candidates:
        return base_duration
    # Slight preference for shorter cuts to keep energy up.
    weights = [4, 2, 1][: len(candidates)]
    return rng.choices(candidates, weights=weights, k=1)[0]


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
    seed: int | None = None,
) -> list[CutDecision]:
    """Convert ordered segments into CutDecisions aligned to the timeline.

    The function:
      - Varies clip durations while snapping cut points to a beat grid.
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

        remaining = target_duration - cursor
        desired_duration = min(
            segment.duration_seconds,
            pacing.max_clip_length_seconds,
            remaining,
        )

        if beat_interval > 0.0:
            desired_duration = _vary_clip_duration(
                base_duration=desired_duration,
                min_duration=pacing.min_clip_length_seconds,
                max_duration=min(pacing.max_clip_length_seconds, segment.duration_seconds, remaining),
                beat_interval=beat_interval,
                seed=seed,
            )
        else:
            # Without a beat grid, still vary the length modestly.
            rng = random.Random(seed)
            candidates = [
                d
                for d in (
                    pacing.min_clip_length_seconds,
                    pacing.default_clip_length_seconds,
                    pacing.max_clip_length_seconds,
                )
                if d <= min(segment.duration_seconds, remaining)
            ]
            desired_duration = rng.choice(candidates) if candidates else desired_duration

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
