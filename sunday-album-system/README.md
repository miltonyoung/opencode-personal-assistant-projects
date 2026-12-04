:# Sunday Album System

A tethered photo booth system that routes Capture One photos to party-specific albums on a Synology NAS and shares them with guests via QR codes.

## Quick links

| Topic | File |
|---|---|
| System overview + troubleshooting | [`docs/operations-manual.md`](docs/operations-manual.md) |
| Step-by-step setup | [`docs/setup-guide.md`](docs/setup-guide.md) |
| Current state / checkpoint | [`vault/projects/sunday-album-system/checkpoint-2026-12-04.md`](vault/projects/sunday-album-system/checkpoint-2026-12-04.md) |
| On-site support agent | [`support/README.md`](support/README.md) |
| Ollama + OpenChamber setup | [`docs/ollama-openchamber-setup.md`](docs/ollama-openchamber-setup.md) |
| API documentation | [`api/README.md`](api/README.md) |
| Database setup | [`db/README.md`](db/README.md) |
| Infrastructure / deployment | [`infrastructure/README.md`](infrastructure/README.md) |

## Repository layout

```
sunday-album-system/
├── api/                          # FastAPI backend (CT 106)
│   ├── src/sunday_album_api/   # Application code
│   └── README.md                 # API docs
├── db/                           # PostgreSQL schema and migrations (CT 105)
├── infrastructure/               # Proxmox provisioning and deployment scripts
├── capture-one-scripts/          # AppleScripts for Capture One
│   ├── sundayalbum-auto-tag-party.applescript
│   └── export-unexported.applescript
├── docs/                         # Operator and support documentation
│   ├── operations-manual.md
│   └── setup-guide.md
├── support/                      # On-site support agent resources
│   ├── scripts/diagnose-booth-mac.sh
│   └── README.md
├── .opencode/                    # OpenCode agent and skill definitions
│   ├── agents/sunday-album-support.md
│   └── skills/sunday-album-ops/SKILL.md
├── sundayalbum-watcher.py        # Booth Mac watcher source
├── setup.py                      # py2app build for watcher
├── macos-mount-sunday-album.sh # SMB mount setup for booth Mac
├── config.example.json           # Booth Mac config template
├── opencode.jsonc                # OpenCode project config
└── README.md                     # This file
```

## Support agent

This repo includes a dedicated **Sunday Album Support Agent** for on-site troubleshooting.

- Load it in OpenCode / OpenChamber on the booth Mac.
- Configure Ollama with a local model (`llama3.1`, `qwen2.5`, or `mistral`), or fall back to `kimi-k2.7-code:cloud`.
- The agent is read-only by default and asks for explicit approval before changing anything.

See [`support/README.md`](support/README.md) for details.

## Status

Functionally complete for a first event using DSM File Station share links. Synology Photos shared albums are planned as a future improvement.

See [`docs/operations-manual.md`](docs/operations-manual.md) and the checkpoint for the current state.
