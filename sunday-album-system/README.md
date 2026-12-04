# Sunday Album System

A tethered photo booth system for events. A photographer shoots in Capture One on a booth Mac; each photo is tagged with a party ID, exported, routed to a party-specific folder on a Synology NAS, and shared with guests via a QR code that opens a Synology File Station share link.

## What this repo contains

This is the single source of truth for the Sunday Album system. It contains:

- **Backend API** (`api/`) — FastAPI service running on Proxmox CT 106.
- **Database migrations** (`db/migrations/`) — Numbered SQL schema changes for PostgreSQL on CT 105.
- **Booth Mac resources** (`booth/`) — AppleScripts for Capture One, the photo watcher app source, mount/diagnose scripts, and the booth config template.
- **Documentation** (`docs/`) — Operator manual, setup guide, support agent docs, and planning notes.
- **Server infrastructure** (`infrastructure/`) — Proxmox provisioning scripts, API deployment scripts, and env file templates.
- **Support agent** (`.opencode/`) — OpenCode agent + skill for on-site troubleshooting.

---

## How it works

```
Guest (public internet)
    │
    │ HTTPS DSM share link
    ▼
Synology NAS ────────────────────┐
    ▲                            │
    │ SMB write                  │  File Station share links
Booth Mac                        │
    │ Capture One tether → export JPEG
    │ Watcher copies to SMB share
    ▼
~/sunday_album/parties/<party_id>/
    ▲
    │ active_party.txt
FastAPI app on CT 106 ────────────┘
    │
    │ PostgreSQL
CT 105

iPad (Tailnet) → FastAPI app
```

### Photo flow during an event

1. **Create a party** on the iPad UI and **start a session**.
2. FastAPI writes `active_party.txt` for the booth so Capture One knows the current party.
3. **Tether a shot** in Capture One; the auto-tag script tags the new variant with `party-<id>`.
4. Press `⌘⇧E` to **export unexported variants** to a local staging folder.
5. The **watcher app** sees the new JPEG, reads its IPTC keyword, and copies it to `~/sunday_album/parties/<party_id>/` on the NAS.
6. The iPad shows a **QR code** pointing to a Synology File Station share link for that party folder.
7. Guests scan the code and download full-resolution photos directly from the NAS.

---

## Start here

| I want to... | Go to |
|---|---|
| Understand the system and fix problems | [`docs/operations-manual.md`](docs/operations-manual.md) |
| Set up a new booth Mac | [`docs/setup-guide.md`](docs/setup-guide.md) |
| Set up or fix the support AI on the booth Mac | [`docs/ollama-openchamber-setup.md`](docs/ollama-openchamber-setup.md) |
| Use the on-site support agent | [`docs/support-agent.md`](docs/support-agent.md) |
| Provision/rebuild the server side | [`infrastructure/README.md`](infrastructure/README.md) |
| See the current system state and open decisions | [`vault/projects/sunday-album-system/checkpoint-2026-12-04.md`](vault/projects/sunday-album-system/checkpoint-2026-12-04.md) *(in the Jarvis project)* |

---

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

---

## Key principles

- **Booth resources are self-contained.** The `booth/` folder has everything needed on a booth Mac. Copy it to `/Users/sundayalbum/sunday-album-system/` and follow the setup guide.
- **Server resources are self-contained.** The `infrastructure/` folder has everything needed to provision CT 105 and CT 106 on a Proxmox host. Copy it to `/tmp/...` on the host, run the scripts, then delete it from the host to avoid leaving secrets.
- **Read-only support agent.** The Sunday Album Support Agent can inspect, diagnose, and explain, but it asks for explicit approval before changing anything.
- **No secrets in git.** All real env files are listed in `.gitignore`. Only the `.example` templates are committed.

---

## Support agent

This repo includes a dedicated **Sunday Album Support Agent** for on-site troubleshooting.

- Load it in OpenCode / OpenChamber on the booth Mac.
- Configure Ollama with a local model (`llama3.1`, `qwen2.5`, or `mistral`), or fall back to `kimi-k2.7-code:cloud`.
- The agent is read-only by default and asks for explicit approval before changing anything.

See [`docs/support-agent.md`](docs/support-agent.md) for details.

---

## Status

Functionally complete for a first event using DSM File Station share links. Synology Photos shared albums and public internet access via Cloudflare Tunnel are planned post-first-event improvements.

See [`docs/operations-manual.md`](docs/operations-manual.md) and the checkpoint for the current state.
