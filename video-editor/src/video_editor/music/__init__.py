"""Music module: select and trim tracks from the local music library."""

from .models import MusicLibrary, Track
from .selector import find_tracks, select_track

__all__ = [
    "MusicLibrary",
    "Track",
    "find_tracks",
    "select_track",
]
