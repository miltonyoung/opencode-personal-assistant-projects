"""Rule-based clip scoring for the editor.

This module provides a placeholder scoring system. In the future, AI/ML
clip analysis (object detection, pose estimation, facial expression,
emotion recognition) will replace or augment these heuristics.
"""

from __future__ import annotations

from video_editor.ingest.models import Clip
from video_editor.style.models import StyleTemplate


def _vertical_bonus(clip: Clip, style: StyleTemplate) -> float:
    """Prefer clips that match the style's preferred orientation."""
    if style.output_specs.format == "vertical_9_16" and clip.is_vertical:
        return 0.25
    return 0.0


def _duration_bonus(clip: Clip, style) -> float:
    """Penalize clips that are too short or excessively long."""
    pacing = style.pacing
    duration = clip.duration_seconds
    if duration < pacing.min_clip_length_seconds:
        return -1.0
    if duration > pacing.max_clip_length_seconds * 2:
        return -0.2
    if pacing.min_clip_length_seconds <= duration <= pacing.max_clip_length_seconds:
        return 0.15
    return 0.0


def _log_graded_balance(clip: Clip, style: StyleTemplate, log_ratio: float) -> float:
    """Slightly prefer graded clips when the edit already has many log clips."""
    if clip.classification == "graded" and log_ratio > 0.7:
        return 0.1
    return 0.0


def score_clip(
    clip: Clip,
    style: StyleTemplate,
    *,
    target_type: str = "social_joy",
    log_ratio: float = 0.5,
    seed: int | None = None,
) -> float:
    """Return a heuristic score for how useful *clip* is in the edit.

    Args:
        clip: The source clip to score.
        style: The brand style template being applied.
        target_type: Either ``social_joy`` or ``technical_connection``.
        log_ratio: Current share of log clips in the selected pool.
        seed: Optional seed for deterministic pseudo-random tie breaking.
    """
    import random

    score = 0.5
    score += _vertical_bonus(clip, style)
    score += _duration_bonus(clip, style)
    score += _log_graded_balance(clip, style, log_ratio)

    # Technical connection heuristics: prefer clips with motion potential.
    # Without actual motion analysis, we use frame-rate as a weak proxy for
    # smooth, intentional footage.
    if target_type == "technical_connection":
        score += min(max(clip.fps - 24.0, 0.0) / 60.0, 0.15)

    # Deterministic tie breaker so tests are reproducible.
    rng = random.Random(seed)
    tie_breaker = rng.random() * 0.01 if seed is not None else 0.0
    return score + tie_breaker
