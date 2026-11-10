"""Folder scanning and clip classification utilities."""

from __future__ import annotations

from pathlib import Path

from .models import ClipClassification

VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".m4v",
    ".mkv",
    ".avi",
    ".mts",
    ".m2ts",
    ".webm",
    ".dv",
    ".mpg",
    ".mpeg",
    ".ts",
}


def is_video_file(path: Path) -> bool:
    """Return True if the file extension is a known video container."""
    return path.suffix.lower() in VIDEO_EXTENSIONS


def scan_video_files(source_path: Path | str) -> list[Path]:
    """Return all video files under *source_path* in sorted order."""
    root = Path(source_path)
    if not root.exists():
        raise FileNotFoundError(f"Source folder does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Source path is not a directory: {root}")

    files: list[Path] = []
    for path in root.rglob("*"):
        if path.is_file() and is_video_file(path):
            files.append(path)
    return sorted(files)


def classify_clip(relative_path: Path | str) -> ClipClassification:
    """Classify a clip as log or graded based on its path.

    Per the Rolling Glide recap style:
      - Clips are treated as log by default.
      - Clips inside an ``exports/`` or ``graded/`` subfolder are graded.
    """
    parts = Path(relative_path).parts
    for marker in ("exports", "graded"):
        if marker in parts:
            return ClipClassification.GRADED
    return ClipClassification.LOG
