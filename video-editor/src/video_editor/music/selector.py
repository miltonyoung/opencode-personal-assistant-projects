"""Select music tracks from a MusicLibrary for a given style."""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from video_editor.editor.models import MusicSelection
from video_editor.ingest.probe import extract_metadata


def _extract_audio_duration(probe_data: dict[str, Any]) -> float:
    """Return the duration of an audio-only file from ffprobe output."""
    format_info = probe_data.get("format", {})
    duration_raw = format_info.get("duration")
    if duration_raw is not None:
        return float(duration_raw)

    for stream in probe_data.get("streams", []):
        if stream.get("codec_type") == "audio":
            duration_raw = stream.get("duration")
            if duration_raw is not None:
                return float(duration_raw)
            sample_rate_raw = stream.get("sample_rate")
            samples_raw = stream.get("samples") or stream.get("duration_ts")
            if sample_rate_raw and samples_raw:
                return float(samples_raw) / float(sample_rate_raw)

    return 0.0


from video_editor.style.models import StyleTemplate

from .models import MusicLibrary, Track


def _parse_artist_title(filename: str) -> tuple[str | None, str | None]:
    """Try to extract ``Artist - Title`` from a filename.

    Examples:
      ``Oliver Michael - Higher.wav`` -> ("Oliver Michael", "Higher")
      ``Yuval Maayan - Secret - Instrumental version.wav``
          -> ("Yuval Maayan", "Secret - Instrumental version")
    """
    name = Path(filename).stem
    # Remove common suffixes like " - Instrumental version", " - No Lead Vocals".
    parts = name.split(" - ", 1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return None, name


def _extract_genre_from_path(relative_path: str) -> str | None:
    """Infer a genre/mood hint from the parent folder or filename keywords."""
    lowered = relative_path.lower()
    if "sfx" in lowered or "sound effect" in lowered:
        return "sfx"
    return None


def _build_track(file_path: Path, root: Path | None = None, is_sfx: bool = False) -> Track | None:
    """Create a Track from a single audio file."""
    suffix = file_path.suffix.lower()
    if suffix not in {".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg"}:
        return None

    relative = file_path.relative_to(root) if root else file_path.name
    artist, title = _parse_artist_title(file_path.name)
    try:
        meta = extract_metadata(file_path)
    except RuntimeError:
        return None

    return Track(
        absolute_path=str(file_path),
        relative_path=str(relative),
        filename=file_path.name,
        title=title,
        artist=artist,
        duration_seconds=_extract_audio_duration(meta["probe_metadata"]),
        genre_hint=_extract_genre_from_path(str(relative)),
        is_sfx=is_sfx,
        bpm=None,
        mood_hint=None,
        probe_metadata=meta["probe_metadata"],
    )


def build_track_from_file(path: Path | str) -> Track:
    """Build a Track from a single music file on disk."""
    file_path = Path(path).resolve()
    if not file_path.exists():
        raise FileNotFoundError(f"Music track not found: {file_path}")
    if not file_path.is_file():
        raise ValueError(f"Not a file: {file_path}")

    track = _build_track(file_path)
    if track is None:
        raise ValueError(f"Unsupported audio file: {file_path}")
    # Default BPM for the TannyTeeY track used in Rolling Glide recaps.
    if track.bpm is None and "TannyTeeY - Usawomera" in track.filename:
        track = track.model_copy(update={"bpm": 122.0})
    return track


def build_music_library(library_path: Path | str) -> MusicLibrary:
    """Scan the configured local music library and return a MusicLibrary."""
    root = Path(library_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Music library not found: {root}")

    music_dir = root / "MUSIC"
    sfx_dir = root / "SFX"
    tracks: list[Track] = []

    for subdir, is_sfx in [(music_dir, False), (sfx_dir, True)]:
        if not subdir.exists():
            continue
        for file_path in sorted(subdir.rglob("*")):
            track = _build_track(file_path, root=root, is_sfx=is_sfx)
            if track is not None:
                tracks.append(track)

    return MusicLibrary(root_path=str(root), tracks=tracks)


def _normalize(value: str) -> str:
    """Lowercase a genre/mood string and strip non-alphanumeric characters.

    This lets "R&B" match "rb" or "rnb", and "Neo-Soul" match "neosoul".
    """
    lowered = value.lower()
    return "".join(ch for ch in lowered if ch.isalnum())


def _matches_genre(track: Track, genre: str) -> bool:
    """Return True if *genre* matches track metadata in a fuzzy way."""
    normalized_genre = _normalize(genre)
    haystack = " ".join(
        [
            track.filename,
            track.title or "",
            track.artist or "",
            track.genre_hint or "",
            track.mood_hint or "",
        ]
    ).lower()
    # Allow direct substring match plus normalized match.
    if genre.lower() in haystack:
        return True
    normalized_haystack = "".join(ch for ch in haystack if ch.isalnum())
    return normalized_genre in normalized_haystack


def _track_matches_genres(track: Track, genres: Iterable[str]) -> bool:
    """Return True if any requested genre appears in the track metadata."""
    return any(_matches_genre(track, genre) for genre in genres)


def find_tracks(
    library: MusicLibrary,
    style: StyleTemplate,
    *,
    min_duration_seconds: float | None = None,
) -> list[Track]:
    """Return music tracks from *library* that fit *style*.

    Filtering rules:
      - Exclude SFX.
      - Prefer tracks whose duration is at least the target edit length.
      - Match genre hints if the style lists preferred genres.
    """
    target_duration = min_duration_seconds or style.pacing.target_length_seconds
    candidates = [
        t for t in library.music_tracks if t.duration_seconds >= target_duration
    ]

    if not candidates:
        return []

    genres = style.music_rules.artlist_genres
    if genres:
        matched = [t for t in candidates if _track_matches_genres(t, genres)]
        if matched:
            return matched

    return candidates


def select_track(
    library: MusicLibrary,
    style: StyleTemplate,
    *,
    preferred_genres: list[str] | None = None,
    min_duration_seconds: float | None = None,
) -> Track | None:
    """Pick the best single track for the edit.

    Returns ``None`` if no suitable track exists.
    """
    target_duration = min_duration_seconds or style.pacing.target_length_seconds
    genres = preferred_genres or style.music_rules.artlist_genres

    # First try genre-filtered tracks that are long enough.
    candidates = find_tracks(library, style, min_duration_seconds=target_duration)
    if genres:
        candidates = [t for t in candidates if _track_matches_genres(t, genres)]

    # If no genre match is long enough, accept any genre match regardless of duration.
    if not candidates and genres:
        candidates = [
            t for t in library.music_tracks if _track_matches_genres(t, genres)
        ]

    # Final fallback: any music track that is long enough.
    if not candidates:
        candidates = [
            t for t in library.music_tracks if t.duration_seconds >= target_duration
        ]

    if not candidates:
        return None

    # Prefer shorter tracks that still cover the target duration to avoid
    # wasting library material; tie-break by filename for determinism.
    suitable = [t for t in candidates if t.duration_seconds >= target_duration]
    if not suitable:
        suitable = candidates

    suitable.sort(key=lambda t: (t.duration_seconds, t.filename))
    return suitable[0]


def create_music_selection(
    track: Track,
    style: StyleTemplate,
    *,
    start_seconds: float = 0.0,
    end_seconds: float | None = None,
) -> MusicSelection:
    """Create a MusicSelection for the editor from a Track.

    If *end_seconds* is not provided, the selection is trimmed to the style's
    target duration starting at *start_seconds*.
    """
    target = end_seconds or (start_seconds + style.pacing.target_length_seconds)
    target = min(target, track.duration_seconds)
    bpm = track.bpm or _extract_bpm_from_metadata(track) or style.pacing.default_bpm

    return MusicSelection(
        absolute_path=track.absolute_path,
        relative_path=track.relative_path,
        title=track.title,
        artist=track.artist,
        duration_seconds=track.duration_seconds,
        edit_start_seconds=start_seconds,
        edit_end_seconds=target,
        bpm=bpm,
        mood=track.mood_hint,
    )


def _extract_bpm_from_metadata(track: Track) -> float | None:
    """Try to extract a BPM value from ffprobe metadata tags."""
    probe = track.probe_metadata
    format_tags = probe.get("format", {}).get("tags", {})
    stream_tags = {}
    for stream in probe.get("streams", []):
        stream_tags.update(stream.get("tags", {}))

    for tag_value in {**format_tags, **stream_tags}.values():
        if isinstance(tag_value, str):
            match = re.search(r"(\d+(?:\.\d+)?)", tag_value)
            if match and "bpm" in tag_value.lower():
                try:
                    return float(match.group(1))
                except ValueError:
                    continue
    return None
