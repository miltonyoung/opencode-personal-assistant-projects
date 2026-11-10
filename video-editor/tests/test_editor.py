"""Tests for the editor pipeline."""

from __future__ import annotations

from pathlib import Path

import pytest

from video_editor.editor import (
    EditDecisionList,
    SegmentType,
    apply_style,
    build_cut_decisions,
    score_clip,
    select_segments,
    sequence_segments,
)
from video_editor.editor.models import Segment
from video_editor.ingest.models import Clip, ClipClassification, ClipIndex
from video_editor.style.models import StyleTemplate


def _fake_clip(
    filename: str,
    duration: float = 5.0,
    width: int = 1080,
    height: int = 1920,
    fps: float = 30.0,
    classification: ClipClassification = ClipClassification.LOG,
) -> Clip:
    return Clip(
        relative_path=filename,
        absolute_path=f"/fake/event/{filename}",
        filename=filename,
        classification=classification,
        duration_seconds=duration,
        width=width,
        height=height,
        fps=fps,
        codec="h264",
    )


@pytest.fixture
def recap_style() -> StyleTemplate:
    from video_editor.style import get_default_style

    return get_default_style("rolling-glide-recap")


@pytest.fixture
def sample_index() -> ClipIndex:
    return ClipIndex(
        source_path="/fake/event",
        clips=[
            _fake_clip(
                "001_welcome.mp4", duration=3.0, width=1080, height=1920, fps=30.0
            ),
            _fake_clip(
                "002_laugh.mp4", duration=4.0, width=1080, height=1920, fps=30.0
            ),
            _fake_clip(
                "003_hands.mp4", duration=2.5, width=1080, height=1920, fps=60.0
            ),
            _fake_clip(
                "004_group.mp4", duration=6.0, width=1080, height=1920, fps=30.0
            ),
            _fake_clip(
                "005_horizontal.mov", duration=4.0, width=1920, height=1080, fps=24.0
            ),
            _fake_clip(
                "006_short.mov", duration=0.3, width=1080, height=1920, fps=30.0
            ),
        ],
    )


class TestScoring:
    def test_vertical_clip_scores_higher(self, recap_style: StyleTemplate):
        vertical = _fake_clip("v.mp4", width=1080, height=1920)
        horizontal = _fake_clip("h.mp4", width=1920, height=1080)
        assert score_clip(vertical, recap_style, seed=1) > score_clip(
            horizontal, recap_style, seed=1
        )

    def test_short_clip_is_penalized(self, recap_style: StyleTemplate):
        short = _fake_clip("short.mp4", duration=0.3)
        normal = _fake_clip("normal.mp4", duration=3.0)
        assert score_clip(short, recap_style, seed=1) < score_clip(
            normal, recap_style, seed=1
        )

    def test_technical_clip_prefers_high_fps(self, recap_style: StyleTemplate):
        smooth = _fake_clip("smooth.mp4", fps=60.0)
        standard = _fake_clip("standard.mp4", fps=24.0)
        assert score_clip(
            smooth, recap_style, target_type="technical_connection", seed=1
        ) > score_clip(
            standard, recap_style, target_type="technical_connection", seed=1
        )


class TestSelector:
    def test_selects_only_usable_clips(
        self, sample_index: ClipIndex, recap_style: StyleTemplate
    ):
        segments = select_segments(sample_index, recap_style, seed=1)
        assert all(
            s.clip.duration_seconds >= recap_style.pacing.min_clip_length_seconds
            for s in segments
        )

    def test_social_joy_majority(
        self, sample_index: ClipIndex, recap_style: StyleTemplate
    ):
        segments = select_segments(sample_index, recap_style, seed=1)
        social = [s for s in segments if s.segment_type == SegmentType.SOCIAL_JOY]
        technical = [
            s for s in segments if s.segment_type == SegmentType.TECHNICAL_CONNECTION
        ]
        assert len(social) >= len(technical)

    def test_segments_are_trimmed(
        self, sample_index: ClipIndex, recap_style: StyleTemplate
    ):
        segments = select_segments(sample_index, recap_style, seed=1)
        for seg in segments:
            assert seg.source_start_seconds > 0 or seg.clip.duration_seconds < 0.5
            assert (
                seg.duration_seconds <= recap_style.pacing.default_clip_length_seconds
            )


class TestSequencer:
    def test_chronological_sort(self, recap_style: StyleTemplate):
        segments = [
            Segment(
                segment_id="b",
                clip=_fake_clip("002_b.mp4"),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="a",
                clip=_fake_clip("001_a.mp4"),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
        ]
        ordered = sequence_segments(segments, "chronological")
        assert ordered[0].segment_id == "a"

    def test_peak_first_moves_social_to_front(self, recap_style: StyleTemplate):
        segments = [
            Segment(
                segment_id="open",
                clip=_fake_clip("001_open.mp4"),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="tech",
                clip=_fake_clip("002_tech.mp4"),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.TECHNICAL_CONNECTION,
            ),
            Segment(
                segment_id="peak",
                clip=_fake_clip("003_peak.mp4"),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
        ]
        ordered = sequence_segments(segments, "peak_first")
        assert ordered[0].segment_id == "open"

    def test_energy_montage_interleaves(self):
        segments = [
            Segment(
                segment_id="s1",
                clip=_fake_clip("001.mp4"),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="s2",
                clip=_fake_clip("002.mp4"),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="t1",
                clip=_fake_clip("003.mp4"),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.TECHNICAL_CONNECTION,
            ),
        ]
        ordered = sequence_segments(segments, "energy_montage")
        assert ordered[0].segment_type == SegmentType.SOCIAL_JOY
        assert ordered[1].segment_type == SegmentType.TECHNICAL_CONNECTION
        assert ordered[2].segment_type == SegmentType.SOCIAL_JOY


class TestCutter:
    def test_builds_cuts_within_target_duration(self, recap_style: StyleTemplate):
        segments = [
            Segment(
                segment_id="a",
                clip=_fake_clip("001.mp4", duration=4.0),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="b",
                clip=_fake_clip("002.mp4", duration=4.0),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="c",
                clip=_fake_clip("003.mp4", duration=4.0),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.TECHNICAL_CONNECTION,
            ),
        ]
        cuts = build_cut_decisions(segments, recap_style)
        total = sum(c.timeline_end_seconds - c.timeline_start_seconds for c in cuts)
        assert total <= recap_style.pacing.target_length_seconds + 0.1

    def test_final_cut_is_slow_motion(self, recap_style: StyleTemplate):
        segments = [
            Segment(
                segment_id="a",
                clip=_fake_clip("001.mp4", duration=4.0),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="b",
                clip=_fake_clip("002.mp4", duration=4.0),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.TECHNICAL_CONNECTION,
            ),
        ]
        cuts = build_cut_decisions(segments, recap_style)
        assert cuts[-1].is_slow_motion is True
        assert cuts[-1].speed == 0.5

    def test_music_duration_shortens_edit(self, recap_style: StyleTemplate):
        segments = [
            Segment(
                segment_id="a",
                clip=_fake_clip("001.mp4", duration=4.0),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="b",
                clip=_fake_clip("002.mp4", duration=4.0),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.SOCIAL_JOY,
            ),
            Segment(
                segment_id="c",
                clip=_fake_clip("003.mp4", duration=4.0),
                source_start_seconds=0.5,
                source_end_seconds=2.5,
                segment_type=SegmentType.TECHNICAL_CONNECTION,
            ),
        ]
        cuts = build_cut_decisions(segments, recap_style, music_duration_seconds=10.0)
        total = sum(c.timeline_end_seconds - c.timeline_start_seconds for c in cuts)
        assert total <= 10.5


class TestApplyStyle:
    def test_end_to_end_produces_edl(
        self, sample_index: ClipIndex, recap_style: StyleTemplate
    ):
        edl = apply_style(sample_index, recap_style, seed=1)
        assert isinstance(edl, EditDecisionList)
        assert len(edl.cuts) > 0
        assert edl.duration_seconds <= recap_style.pacing.target_length_seconds + 0.5

    def test_social_joy_majority_in_edl(
        self, sample_index: ClipIndex, recap_style: StyleTemplate
    ):
        edl = apply_style(sample_index, recap_style, seed=1)
        counts = edl.segment_type_counts
        assert counts.get("social_joy", 0) >= counts.get("technical_connection", 0)

    def test_edl_round_trip(
        self, sample_index: ClipIndex, recap_style: StyleTemplate, tmp_path: Path
    ):
        edl = apply_style(sample_index, recap_style, seed=1)
        out = tmp_path / "edl.json"
        edl.save(out)
        loaded = EditDecisionList.load(out)
        assert len(loaded.cuts) == len(edl.cuts)
        assert loaded.duration_seconds == pytest.approx(edl.duration_seconds, abs=0.001)


class TestStyleParser:
    def test_default_rolling_glide_recap_loads(self):
        from video_editor.style import get_default_style

        style = get_default_style("rolling-glide-recap")
        assert style.name == "Rolling Glide — Recap"
        assert style.shot_priority.social_joy_pct == 75.0
        assert style.shot_priority.technical_connection_pct == 25.0

    def test_unknown_default_raises(self):
        from video_editor.style import StyleParseError, get_default_style

        with pytest.raises(StyleParseError):
            get_default_style("not-a-style")

    def test_yaml_style_file_parses(self, tmp_path: Path):
        from video_editor.style import parse_style_file

        style_path = tmp_path / "test_style.yaml"
        style_path.write_text(
            """
name: Test Brand
purpose: Just a test
domain_tag: test
pacing:
  target_length_seconds: 45.0
shot_priority:
  social_joy_pct: 80.0
  technical_connection_pct: 20.0
"""
        )
        style = parse_style_file(style_path)
        assert style.name == "Test Brand"
        assert style.pacing.target_length_seconds == 45.0
