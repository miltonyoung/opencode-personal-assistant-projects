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

## Active next step: Phase 2 — Core pipeline (recap MVP)

The minimum viable pipeline for the first Rolling Glide recap is:

1. **Intake:** read a source footage folder and build a clip index.
2. **Editor:** apply the Rolling Glide recap style template (shot priority, pacing, structure).
3. **Sound designer:** pick music from the configured local library.
4. **Finisher:** cut clips to music beats, add logo overlay, encode reference render, output EDL.

Start by implementing `src/ingest/` and `src/editor/` with unit tests, then wire the sound designer and finisher.

See the detailed Phase 2 section in the plan for the full pipeline roles.

## Important rules

- This is a **build project**, not a working editor. Do not accept video files from Milton expecting to process them until the pipeline is implemented.
- The only active validation style is **Rolling Glide recap**.
- Always commit and push after each session so both Jarvis instances stay in sync.
- Brand-specific styles belong in their own project folders (e.g., `/app-projects/roll-n-glide/video-styles/`). The engine itself stays generic.
