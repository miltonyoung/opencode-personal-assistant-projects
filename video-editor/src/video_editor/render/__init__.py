"""Render module: assemble clips, overlays, captions, and audio into a video."""

from .ffmpeg import assemble_edit

__all__ = ["assemble_edit"]
