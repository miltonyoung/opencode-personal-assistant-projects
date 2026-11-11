"""Simple CLI entry point for local render jobs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from video_editor.editor import apply_style
from video_editor.editor.models import MusicSelection
from video_editor.edl.resolve import export_resolve_edl
from video_editor.ingest import build_clip_index
from video_editor.music.models import Track
from video_editor.music.selector import (
    build_music_library,
    build_track_from_file,
    create_music_selection,
    select_track,
)
from video_editor.render.ffmpeg import assemble_edit
from video_editor.style import parse_style_file


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    parser = argparse.ArgumentParser(
        description="Render a brand recap video from source footage"
    )
    parser.add_argument("source", help="Path to source footage folder")
    parser.add_argument(
        "--style",
        "-s",
        default="/app-projects/roll-n-glide/video-styles/recap.md",
        help="Path to style template",
    )
    parser.add_argument(
        "--music-library",
        "-m",
        default="/Users/milton/Desktop/CreativeBridge/artlist-io",
        help="Path to local music library",
    )
    parser.add_argument(
        "--music-track",
        default=None,
        help="Use a specific music track file instead of auto-selecting from the library",
    )
    parser.add_argument(
        "--output", "-o", required=True, help="Output directory for render and EDL"
    )
    parser.add_argument(
        "--logo", "-l", default=None, help="Optional logo overlay image/animation"
    )
    parser.add_argument(
        "--structure",
        default=None,
        help="Override edit structure (chronological, peak_first, energy_montage)",
    )
    parser.add_argument(
        "--fps", type=int, default=30, help="Output frame rate (default 30)"
    )
    args = parser.parse_args(argv)

    source = Path(args.source).resolve()
    output_dir = Path(args.output).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[ingest] scanning {source}")
    index = build_clip_index(source)
    print(f"[ingest] found {len(index.clips)} clips")

    print(f"[style] loading {args.style}")
    style = parse_style_file(args.style)

    track: Track | None
    music: MusicSelection | None

    if args.music_track:
        print(f"[music] using specified track {args.music_track}")
        track = build_track_from_file(args.music_track)
        music = create_music_selection(track, style)
        print(f"[music] selected {track.title or track.filename}")
    else:
        print(f"[music] scanning {args.music_library}")
        library = build_music_library(args.music_library)
        track = select_track(library, style)
        music = create_music_selection(track, style) if track else None
        if music and track:
            print(f"[music] selected {track.title or track.filename}")
        else:
            print("[music] no suitable track found")

    print("[editor] building EDL")
    edl = apply_style(index, style, music=music, structure=args.structure)
    print(f"[editor] {len(edl.cuts)} cuts, {edl.duration_seconds:.1f}s")

    edl_path = output_dir / "edit.edl"
    export_resolve_edl(edl, edl_path)
    print(f"[edl] wrote {edl_path}")

    render_path = output_dir / "draft.mp4"
    print(f"[render] encoding {render_path}")
    assemble_edit(
        edl,
        render_path,
        music_path=music.absolute_path if music else None,
        logo_path=args.logo,
        target_fps=args.fps,
    )
    print(f"[render] done {render_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
