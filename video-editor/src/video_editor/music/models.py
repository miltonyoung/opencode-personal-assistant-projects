"""Data models for the music library and track selection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class Track(BaseModel):
    """A single music or SFX file discovered in the library."""

    absolute_path: str
    relative_path: str
    filename: str
    title: str | None = None
    artist: str | None = None
    duration_seconds: float = Field(ge=0.0)
    genre_hint: str | None = None
    mood_hint: str | None = None
    is_vocal: bool | None = None
    is_instrumental: bool | None = None
    bpm: float | None = None
    is_sfx: bool = False
    probe_metadata: dict[str, Any] = Field(default_factory=dict)


class MusicLibrary(BaseModel):
    """A snapshot of the local music library."""

    root_path: str
    music_folder: str = "MUSIC"
    sfx_folder: str = "SFX"
    tracks: list[Track] = Field(default_factory=list)

    @property
    def music_tracks(self) -> list[Track]:
        return [t for t in self.tracks if not t.is_sfx]

    @property
    def sfx_tracks(self) -> list[Track]:
        return [t for t in self.tracks if t.is_sfx]

    def save(self, path: Path | str) -> None:
        Path(path).write_text(self.model_dump_json(indent=2))

    @classmethod
    def load(cls, path: Path | str) -> MusicLibrary:
        return cls.model_validate_json(Path(path).read_text())
