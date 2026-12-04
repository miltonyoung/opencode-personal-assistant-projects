:# Sunday Album Support Agent

This directory contains the **Sunday Album Support Agent** — an OpenCode agent designed to run on the booth Mac and help operators troubleshoot, set up, and operate the Sunday Album photo booth system.

## What it is

- An OpenCode agent definition: `.opencode/agents/sunday-album-support.md`
- An operations skill: `.opencode/skills/sunday-album-ops/SKILL.md`
- A knowledge base: `docs/operations-manual.md` and `docs/setup-guide.md`
- Diagnostic scripts: `support/scripts/`

## How to use it

### Option A: OpenChamber app on the booth Mac (recommended for events)

1. Install [OpenChamber](https://opencode.ai) on the booth Mac.
2. Open OpenChamber and create/load a project pointing at this repo.
3. Configure the agent to use `sunday-album-support`.
4. Connect to a local Ollama model, or use `kimi-k2.7-code:cloud` as fallback.
5. The operator can now ask questions like:
   - "Why aren't my photos showing up?"
   - "How do I set up a new booth Mac?"
   - "Diagnose Sunday Album"
   - "The QR code isn't loading"

### Option B: OpenCode CLI / desktop app

1. Open OpenCode pointing at this repo.
2. Select the `sunday-album-support` agent.
3. Start a chat.

## Local model recommendation

For free local inference on a modern Mac:

- **Llama 3.1 8B** — fast, fits on most Macs with 16GB+ RAM
- **Qwen 2.5 7B** — strong coding and instruction following
- **Mistral 7B Instruct** — good general reasoning

Install via Ollama:

```bash
ollama pull llama3.1
ollama pull qwen2.5
ollama pull mistral
```

If the local model is too slow or inaccurate for complex troubleshooting, fall back to:

```
kimi-k2.7-code:cloud
```

## Agent behavior

- **Read-only by default.** It can inspect files, run diagnostics, and explain procedures.
- **Always confirms before changing anything.** It will ask the operator before editing configs, restarting apps, remounting shares, etc.
- **Expert in Sunday Album.** It knows every component, configuration file, and common failure mode.

## Diagnostic scripts

### `support/scripts/diagnose-booth-mac.sh`

Run this on the booth Mac for a quick health check.

```bash
./support/scripts/diagnose-booth-mac.sh
```

JSON output for programmatic use:

```bash
./support/scripts/diagnose-booth-mac.sh --json
```

Checks include:
- Tailscale status
- Network reachability
- SMB mount status and writability
- Booth configuration files
- Capture One scripts
- Watcher app status and log
- API reachability
- Party folders on NAS

## Knowledge base

| File | Purpose |
|---|---|
| `docs/operations-manual.md` | Complete system reference, troubleshooting, recovery procedures |
| `docs/setup-guide.md` | Step-by-step setup for new booth Macs |
| `checkpoint-2026-12-04.md` | Current system state and open decisions |

## Keeping the agent up to date

Whenever the system changes:

1. Update `docs/operations-manual.md` and `docs/setup-guide.md`.
2. Update `.opencode/skills/sunday-album-ops/SKILL.md` if procedures change.
3. Update diagnostic scripts if new checks are needed.
4. Commit and push the changes.

The agent's knowledge comes from these files, so keeping them accurate is essential.
