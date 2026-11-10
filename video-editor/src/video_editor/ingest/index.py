"""Build, persist, and load a ClipIndex from a source footage folder."""

from __future__ import annotations

from pathlib import Path

from .models import Clip, ClipIndex
from .probe import extract_metadata
from .scanner import classify_clip, scan_video_files


def build_clip_index(source_path: Path | str) -> ClipIndex:
    """Scan *source_path* and return a populated ClipIndex."""
    root = Path(source_path).resolve()
    video_files = scan_video_files(root)

    clips: list[Clip] = []
    for absolute_path in video_files:
        relative_path = absolute_path.relative_to(root)
        metadata = extract_metadata(absolute_path)

        if not metadata["has_video_stream"]:
            # Skip files with no usable video stream instead of crashing the index.
            continue

        classification = classify_clip(relative_path)
        clips.append(
            Clip(
                relative_path=str(relative_path),
                absolute_path=str(absolute_path),
                filename=absolute_path.name,
                classification=classification,
                duration_seconds=metadata["duration_seconds"],
                width=metadata["width"],
                height=metadata["height"],
                fps=metadata["fps"],
                codec=metadata["codec"],
                pixel_format=metadata["pixel_format"],
                bitrate_bps=metadata["bitrate_bps"],
                rotation=metadata["rotation"],
                has_video_stream=metadata["has_video_stream"],
                probe_metadata=metadata["probe_metadata"],
            )
        )

    return ClipIndex(source_path=str(root), clips=clips)


def load_clip_index(path: Path | str) -> ClipIndex:
    """Load a previously saved ClipIndex from disk."""
    return ClipIndex.load(path)


def save_clip_index(index: ClipIndex, path: Path | str) -> None:
    """Save a ClipIndex to disk as JSON."""
    index.save(path)
