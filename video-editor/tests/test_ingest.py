"""Tests for the ingest pipeline."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from video_editor.ingest import (
    ClipClassification,
    build_clip_index,
    classify_clip,
    is_video_file,
    scan_video_files,
)
from video_editor.ingest.models import ClipIndex
from video_editor.ingest.probe import extract_metadata


class TestScanner:
    def test_is_video_file_recognizes_common_extensions(self, tmp_path: Path):
        assert is_video_file(tmp_path / "clip.mp4")
        assert is_video_file(tmp_path / "clip.MOV")
        assert not is_video_file(tmp_path / "thumb.jpg")

    def test_scan_video_files_finds_videos_sorted(self, tmp_path: Path):
        (tmp_path / "b.mp4").write_text("")
        (tmp_path / "a.mov").write_text("")
        (tmp_path / "c.txt").write_text("")
        found = scan_video_files(tmp_path)
        assert [p.name for p in found] == ["a.mov", "b.mp4"]

    def test_scan_video_files_rejects_missing_path(self):
        with pytest.raises(FileNotFoundError):
            scan_video_files("/not/a/real/path")


class TestClassification:
    def test_log_by_default(self):
        assert classify_clip("event/clips/shot_01.mp4") == ClipClassification.LOG

    def test_graded_in_exports_subfolder(self):
        assert classify_clip("event/exports/graded_01.mp4") == ClipClassification.GRADED

    def test_graded_in_graded_subfolder(self):
        assert classify_clip("event/graded/clip.mp4") == ClipClassification.GRADED


class TestProbeMocked:
    def test_extract_metadata_parses_video_stream(self, monkeypatch: Any):
        probe_fixture = {
            "streams": [
                {
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 1080,
                    "height": 1920,
                    "r_frame_rate": "30000/1001",
                    "avg_frame_rate": "30000/1001",
                    "duration": "5.000000",
                    "pix_fmt": "yuv420p",
                    "bit_rate": "5000000",
                    "side_data_list": [{"rotation": -90}],
                }
            ],
            "format": {"duration": "5.000000", "bit_rate": "6000000"},
        }

        def fake_run(cmd, **kwargs):
            class Result:
                returncode = 0
                stdout = json.dumps(probe_fixture)
                stderr = ""

            return Result()

        monkeypatch.setattr(subprocess, "run", fake_run)
        meta = extract_metadata("/fake/vertical.mp4")

        assert meta["width"] == 1080
        assert meta["height"] == 1920
        assert meta["duration_seconds"] == 5.0
        assert round(meta["fps"], 2) == 29.97
        assert meta["codec"] == "h264"
        assert meta["pixel_format"] == "yuv420p"
        assert meta["bitrate_bps"] == 5000000
        assert meta["rotation"] == -90
        assert meta["has_video_stream"] is True

    def test_extract_metadata_handles_no_video_stream(self, monkeypatch: Any):
        probe_fixture = {"streams": [], "format": {"duration": "10.0"}}

        def fake_run(cmd, **kwargs):
            class Result:
                returncode = 0
                stdout = json.dumps(probe_fixture)
                stderr = ""

            return Result()

        monkeypatch.setattr(subprocess, "run", fake_run)
        meta = extract_metadata("/fake/audio_only.m4a")
        assert meta["has_video_stream"] is False


def _ffmpeg_path() -> str | None:
    from_path = shutil.which("ffmpeg")
    if from_path:
        return from_path
    brew_path = Path("/opt/homebrew/bin/ffmpeg")
    return str(brew_path) if brew_path.exists() else None


@pytest.mark.skipif(_ffmpeg_path() is None, reason="FFmpeg not available")
class TestIngestIntegration:
    @pytest.fixture
    def sample_folder(self, tmp_path: Path):
        root = tmp_path / "event_2026_07_16"
        clips = root / "clips"
        exports = root / "exports"
        clips.mkdir(parents=True)
        exports.mkdir(parents=True)

        ffmpeg = _ffmpeg_path()
        assert ffmpeg is not None

        # Vertical 9:16 clip, 1 second, 30 fps
        vertical = clips / "vertical.mp4"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-f",
                "lavfi",
                "-i",
                "testsrc=duration=1:size=1080x1920:rate=30",
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                str(vertical),
            ],
            check=True,
            capture_output=True,
        )

        # Horizontal 16:9 clip, 2 seconds, 24 fps
        horizontal = clips / "horizontal.mov"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-f",
                "lavfi",
                "-i",
                "testsrc=duration=2:size=1920x1080:rate=24",
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                str(horizontal),
            ],
            check=True,
            capture_output=True,
        )

        # Graded export clip
        graded = exports / "graded.mp4"
        shutil.copy(vertical, graded)

        return root

    def test_build_clip_index_end_to_end(self, sample_folder: Path):
        index = build_clip_index(sample_folder)

        assert len(index.clips) == 3
        assert index.total_duration_seconds == pytest.approx(4.0, abs=0.1)
        assert len(index.log_clips) == 2
        assert len(index.graded_clips) == 1
        assert len(index.vertical_clips) == 2  # vertical + copied graded

    def test_clip_index_round_trip(self, sample_folder: Path, tmp_path: Path):
        index = build_clip_index(sample_folder)
        out = tmp_path / "index.json"
        index.save(out)
        loaded = ClipIndex.load(out)
        assert len(loaded.clips) == len(index.clips)
        assert loaded.total_duration_seconds == pytest.approx(
            index.total_duration_seconds, abs=0.001
        )
