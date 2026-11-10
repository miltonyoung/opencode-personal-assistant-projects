"""Ingest module: discover source clips and build a searchable clip index."""

from .index import build_clip_index, load_clip_index, save_clip_index
from .models import Clip, ClipClassification, ClipIndex
from .scanner import classify_clip, is_video_file, scan_video_files

__all__ = [
    "Clip",
    "ClipClassification",
    "ClipIndex",
    "build_clip_index",
    "classify_clip",
    "is_video_file",
    "load_clip_index",
    "save_clip_index",
    "scan_video_files",
]
