"""Tests for the music module."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from video_editor.music import find_tracks, select_track
from video_editor.music.selector import (
    _parse_artist_title,
    build_music_library,
    create_music_selection,
)
from video_editor.style import get_default_style


def _ffmpeg_path() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    brew_path = Path("/opt/homebrew/bin/ffmpeg")
    return str(brew_path) if brew_path.exists() else None


@pytest.fixture
def recap_style():
    return get_default_style("rolling-glide-recap")


@pytest.fixture
def sample_library(tmp_path: Path):
    root = tmp_path / "artlist-io"
    music_dir = root / "MUSIC"
    sfx_dir = root / "SFX"
    music_dir.mkdir(parents=True)
    sfx_dir.mkdir(parents=True)

    ffmpeg = _ffmpeg_path()
    assert ffmpeg is not None

    # Create a short synthetic music track named "Neo-Soul" so genre matching works.
    neo_soul = music_dir / "Artist One - Neo-Soul Groove.wav"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=5",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(neo_soul),
        ],
        check=True,
        capture_output=True,
    )

    # Create a longer generic track.
    long_track = music_dir / "Artist Two - Long Track.wav"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=880:duration=10",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(long_track),
        ],
        check=True,
        capture_output=True,
    )

    # Create a short SFX file.
    sfx = sfx_dir / "Whoosh.wav"
    subprocess.run(
        [ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=200:duration=1", str(sfx)],
        check=True,
        capture_output=True,
    )

    return root


class TestArtistTitleParsing:
    def test_simple_artist_title(self):
        assert _parse_artist_title("Oliver Michael - Higher.wav") == (
            "Oliver Michael",
            "Higher",
        )

    def test_multi_dash_title(self):
        assert _parse_artist_title(
            "Yuval Maayan - Secret - Instrumental version.wav"
        ) == (
            "Yuval Maayan",
            "Secret - Instrumental version",
        )


@pytest.mark.skipif(_ffmpeg_path() is None, reason="FFmpeg not available")
class TestBuildMusicLibrary:
    def test_discovers_music_and_sfx(self, sample_library: Path):
        library = build_music_library(sample_library)
        assert len(library.music_tracks) == 2
        assert len(library.sfx_tracks) == 1

    def test_excludes_non_audio_files(self, sample_library: Path):
        (sample_library / "MUSIC" / "readme.txt").write_text("not audio")
        library = build_music_library(sample_library)
        assert all(t.filename.endswith(".wav") for t in library.tracks)


class TestTrackSelection:
    def test_select_track_prefers_longer_suitable_track(
        self, sample_library: Path, recap_style
    ):
        library = build_music_library(sample_library)
        track = select_track(library, recap_style)
        assert track is not None, (
            f"no track selected; library has {len(library.music_tracks)} music tracks"
        )
        # Both test tracks are shorter than the 30s recap target; the selector
        # should still return the best available genre match.
        assert track.title == "Neo-Soul Groove"

    def test_find_tracks_returns_music_only(self, sample_library: Path, recap_style):
        library = build_music_library(sample_library)
        tracks = find_tracks(library, recap_style)
        assert all(not t.is_sfx for t in tracks)

    def test_select_track_with_sufficient_duration(
        self, sample_library: Path, recap_style
    ):
        library = build_music_library(sample_library)
        track = select_track(library, recap_style, min_duration_seconds=4.0)
        assert track is not None
        assert track.duration_seconds >= 4.0

    def test_create_music_selection_trims_to_target(
        self, sample_library: Path, recap_style
    ):
        library = build_music_library(sample_library)
        track = select_track(library, recap_style)
        assert track is not None, "no track selected"
        selection = create_music_selection(track, recap_style)
        # Selection is capped to the track duration when the track is shorter than target.
        assert (
            selection.edit_end_seconds - selection.edit_start_seconds
            == pytest.approx(
                min(track.duration_seconds, recap_style.pacing.target_length_seconds),
                abs=0.1,
            )
        )
