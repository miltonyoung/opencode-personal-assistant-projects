# Sunday Album System

A tethered photo booth system that routes Capture One photos to party-specific albums on a Synology NAS and shares them with guests via QR codes.

## Quick links

| Topic | File |
|---|---|---|
| System overview + troubleshooting | [`docs/operations-manual.md`](docs/operations-manual.md) |
| Step-by-step setup | [`docs/setup-guide.md`](docs/setup-guide.md) |
| On-site support agent | [`docs/support-agent.md`](docs/support-agent.md) |
| Ollama + OpenChamber setup | [`docs/ollama-openchamber-setup.md`](docs/ollama-openchamber-setup.md) |
| Current state / checkpoint | [`vault/projects/sunday-album-system/checkpoint-2026-12-04.md`](vault/projects/sunday-album-system/checkpoint-2026-12-04.md) |
| API documentation | [`api/README.md`](api/README.md) |
| Database setup | [`db/README.md`](db/README.md) |
| Infrastructure / deployment | [`infrastructure/README.md`](infrastructure/README.md) |
| Booth Mac resources | [`booth/README.md`](booth/README.md) |

## Repository layout

```
sunday-album-system/
├── README.md                     # This file
├── opencode.jsonc                # OpenCode project config
├── .gitignore
├── .opencode/                    # OpenCode agent and skill definitions
│   ├── agents/sunday-album-support.md
│   └── skills/sunday-album-ops/SKILL.md
├── api/                          # FastAPI backend (CT 106)
│   ├── src/sunday_album_api/     # Application code
│   └── README.md                 # API docs
├── db/                           # PostgreSQL schema and migrations (CT 105)
│   ├── migrations/
│   └── README.md
├── booth/                        # Booth Mac scripts, apps, and config
│   ├── README.md                 # Booth folder quick reference
│   ├── capture-one/              # Capture One AppleScripts
│   │   ├── auto-tag-party.applescript
│   │   └── export-unexported.applescript
│   ├── watcher/                  # Photo watcher source and build
│   │   ├── sundayalbum-watcher.py
│   │   └── setup.py
│   ├── scripts/                  # Booth Mac operational scripts
│   │   ├── mount-smb-share.sh
│   │   └── diagnose.sh
│   └── config.example.json       # Booth Mac config template
├── docs/                         # All documentation
│   ├── operations-manual.md      # System reference + troubleshooting
│   ├── setup-guide.md            # New booth Mac setup
│   ├── ollama-openchamber-setup.md
│   ├── support-agent.md
│   └── plans/                    # Design and planning docs
│       ├── capture-one-auto-export-plan.md
│       └── photo-routing-plan.md
└── infrastructure/               # Server-side provisioning and deployment
    ├── README.md
    ├── init-db.sql               # Initial database schema
    ├── proxmox/                  # Proxmox CT provisioning scripts
    │   ├── provision-sunday-album-app.sh
    │   └── provision-sundayalbum-db.sh
    ├── deploy/                   # API deployment scripts
    │   ├── deploy-sunday-album-app.sh
    │   └── deploy-sunday-album-app-env-example.sh
    └── env/                      # Environment file templates and secrets
        ├── sunday-album-app.env.example
        └── provision.env         # Generated; not committed
```

## Support agent

This repo includes a dedicated **Sunday Album Support Agent** for on-site troubleshooting.

- Load it in OpenCode / OpenChamber on the booth Mac.
- Configure Ollama with a local model (`llama3.1`, `qwen2.5`, or `mistral`), or fall back to `kimi-k2.7-code:cloud`.
- The agent is read-only by default and asks for explicit approval before changing anything.

See [`docs/support-agent.md`](docs/support-agent.md) for details.

## Status

Functionally complete for a first event using DSM File Station share links. Synology Photos shared albums are planned as a future improvement.

See [`docs/operations-manual.md`](docs/operations-manual.md) and the checkpoint for the current state.
