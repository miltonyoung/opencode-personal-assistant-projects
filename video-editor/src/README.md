# video-editor service skeleton

This is the generic AI-assisted video editing engine.

## Layout

- `ingest/` — read source footage folders, parse metadata, build clip index.
- `editor/` — apply brand style template to select clips, order them, and build a cut decision list.
- `style/` — generic style parser and template validator.
- `music/` — match and trim music from the configured local library.
- `render/` — assemble video via FFmpeg + overlays/captions.
- `edl/` — generate Resolve-compatible EDL/timeline and notes file.
- `service/` — API/MCP wrapper so Jarvis can invoke the engine.
- `tests/` — unit tests for each module.
- `fixtures/` — sample style templates and tiny test clips.

## First validation target

Rolling Glide recap style: `/app-projects/roll-n-glide/video-styles/recap.md`

## Dependencies

- Python 3.10+ (managed by `uv`)
- FFmpeg 8.0+ with VideoToolbox support
- HyperFrames CLI (`/opt/homebrew/bin/hyperframes`) for HTML-based overlays if needed
- Local Artlist library at `/Users/milton/Desktop/CreativeBridge/artlist-io`
