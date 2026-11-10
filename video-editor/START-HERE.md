# Start here on any new Jarvis session for the AI video editor

## What this project is

A generic, Jarvis-callable video editing engine. It reads a brand-specific style template, ingests footage, and produces a Resolve-compatible EDL + reference render.

The first style used to validate the engine is the Rolling Glide **recap** style.

## Current state (updated 2026-11-10)

- ✅ Style capture approach locked.
- ✅ First test style written: Rolling Glide recap (`/app-projects/roll-n-glide/video-styles/recap.md`).
- ✅ Architecture locked: standalone service on Milton's MacBook, called by Jarvis.
- ✅ Repos pushed to GitHub. Pull before working.
- ✅ Phase 1 done: MacBook provisioned; HyperFrames installed; service skeleton created.
- 🔄 **Next active step:** build the Phase 2 core pipeline (intake → editor → sound designer → finisher for the recap MVP).

## If you are resuming this project

1. Pull latest:
   ```bash
   cd /app && git pull origin main
   cd /app-projects && git pull origin main
   ```
2. Read the current plan:
   `/app-projects/video-editor/plan.md`
3. Check the progress tracker in that plan.
4. Do the **next uncompleted step only**. Do not jump ahead.

## Active next step: Phase 5 — Jarvis wiring + Phase 4 Validation

The minimum viable pipeline is complete. To use it:

```python
from pathlib import Path
from video_editor.ingest import build_clip_index
from video_editor.style import parse_style_file
from video_editor.music.selector import build_music_library, create_music_selection, select_track
from video_editor.editor import apply_style
from video_editor.edl.resolve import export_resolve_edl
from video_editor.render.ffmpeg import assemble_edit

source = Path("/path/to/event-folder")
style_path = "/app-projects/roll-n-glide/video-styles/recap.md"
music_library = "/Users/milton/Desktop/CreativeBridge/artlist-io"
output_dir = Path("/path/to/output")

index = build_clip_index(source)
style = parse_style_file(style_path)
library = build_music_library(music_library)
track = select_track(library, style)
music = create_music_selection(track, style) if track else None
edl = apply_style(index, style, music=music)

export_resolve_edl(edl, output_dir / "edit.edl")
assemble_edit(
    edl,
    output_dir / "draft.mp4",
    music_path=music.absolute_path if music else None,
    target_fps=style.output_specs.fps,
)
```

Next, expose this through the FastAPI service and add a Jarvis skill so you can say:

> "Jarvis, make a Rolling Glide recap from `/path/to/event-folder`."

Or run a first real render on Rolling Glide footage to validate the output and iterate the recap style.

## Important rules

- This is a **build project**, not a working editor. Do not accept video files from Milton expecting to process them until the pipeline is implemented.
- The only active validation style is **Rolling Glide recap**.
- Always commit and push after each session so both Jarvis instances stay in sync.
- Brand-specific styles belong in their own project folders (e.g., `/app-projects/roll-n-glide/video-styles/`). The engine itself stays generic.
