"""FastAPI service for the video editor engine."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel

from video_editor.editor import apply_style
from video_editor.ingest import build_clip_index
from video_editor.music.selector import (
    build_music_library,
    create_music_selection,
    select_track,
)
from video_editor.style import parse_style_file

app = FastAPI(title="Video Editor Engine")


class RenderRequest(BaseModel):
    source_path: str
    style_path: str | None = None
    music_library_path: str | None = None
    output_path: str | None = None


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/render")
async def render(req: RenderRequest) -> dict[str, str]:
    """Ingest footage, apply style, select music, and return an EDL."""
    source = Path(req.source_path).resolve()
    index = build_clip_index(source)

    if req.style_path:
        style = parse_style_file(req.style_path)
    else:
        from video_editor.style import get_default_style

        style = get_default_style("rolling-glide-recap")

    music = None
    if req.music_library_path:
        library = build_music_library(req.music_library_path)
        track = select_track(library, style)
        if track:
            music = create_music_selection(track, style)

    edl = apply_style(index, style, music=music)

    return {
        "status": "ok",
        "edl_duration_seconds": str(edl.duration_seconds),
        "cuts": str(len(edl.cuts)),
        "music": music.relative_path if music else "",
    }
