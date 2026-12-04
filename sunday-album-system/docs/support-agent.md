# Sunday Album Agents

This repo contains two OpenCode agents for the Sunday Album photo booth system:

- **`sunday-album-support`** — the default, operator-facing agent for operational recovery.
- **`sunday-album-maintainer`** — admin-only; can edit files when properly unlocked.

Both agents are designed to run on the booth Mac, using a local Ollama model (`qwen2.5`) with `kimi-k2.7-code:cloud` as a fallback.

## Sunday Album Support Agent

The **Sunday Album Support Agent** helps operators troubleshoot, set up, and operate the photo booth system.

### What it is

- Agent definition: `.opencode/agents/sunday-album-support.md`
- Operations skill: `.opencode/skills/sunday-album-ops/SKILL.md`
- Knowledge base: `docs/operations-manual.md` and `docs/setup-guide.md`
- Diagnostic scripts: `booth/scripts/`

### How to use it

#### Option A: OpenChamber app on the booth Mac (recommended for events)

1. Install [OpenChamber](https://openchamber.dev) on the booth Mac.
2. Open OpenChamber and create/load a project pointing at this repo.
3. Confirm the project uses `sunday-album-support` as the default agent.
4. Connect to a local Ollama model, or use `kimi-k2.7-code:cloud` as fallback.
5. The operator can now ask questions like:
   - "Why aren't my photos showing up?"
   - "How do I set up a new booth Mac?"
   - "Diagnose Sunday Album"
   - "The QR code isn't loading"

#### Option B: OpenCode CLI / desktop app

1. Open OpenCode pointing at this repo.
2. Select the `sunday-album-support` agent.
3. Start a chat.

### Permissions

`sunday-album-support` is the `default_agent`. It is designed for operational recovery, not strict read-only use:

- **Ask before any edit, shell command, or external directory access.**
- **Subagents are denied.**
- **Event photos under `sunday_album/parties` are hard-denied** — the agent can never modify them, even by accident or with approval.
- **`.env` files are hard-denied** — secrets are never read, written, or echoed.
- **Destructive shell commands are hard-denied:** `rm`, `mv`, `sudo`, `pkill`, `kill`, `launchctl`, `docker`, `psql`, `git push`, `chmod`, `chown`.
- It can read files across the booth Mac for diagnostics.
- Pre-allowed diagnostic commands include `ls`, `cat`, `tail`, `mount`, `pgrep`, `which`, `ps`, `diagnose.sh`, and `mount-smb-share.sh`.

In short: the support agent can inspect anything and apply small, safe fixes to restore Sunday Album workflow, but it must confirm mutations and cannot touch guest photos or secrets.

## Sunday Album Maintainer Agent

There is a second agent in this repo, `sunday-album-maintainer`, defined in `.opencode/agents/sunday-album-maintainer.md`. It is for the owner or on-call technician only, and it can edit files.

**Operators should always use `sunday-album-support`.** The maintainer agent is never the default and is locked behind two requirements:

1. The session must be started from the **Sunday Album Admin launcher**, which sets the environment variable `SUNDAY_ALBUM_MAINTAINER=1`.
2. The **first user message** in the conversation must be exactly:

   ```
   sunday album admin unlock
   ```

The maintainer agent verifies the environment variable with a read-only shell command before it does anything else. If either check fails, it replies with a lockout message and does nothing else.

Even when unlocked, the maintainer agent:

- Asks before every edit, shell command, or external directory access.
- Cannot edit event photos under `sunday_album/parties`.
- Cannot edit `.env` files or handle secrets.
- Cannot use subagents.
- Cannot run destructive shell commands such as `rm`, `mv`, `sudo`, `pkill`, `kill`, `launchctl`, `docker`, `psql`, `git push`, `chmod`, or `chown`.
- Must still confirm each change plan and wait for an explicit "yes" before editing.

For full setup details, see [`docs/maintainer-agent-setup.md`](maintainer-agent-setup.md).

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

## Support agent behavior

- **Operator-first.** It answers as if the reader runs a photo booth, not as if they wrote the software. No jargon, no file paths, no architecture unless asked. Technical depth is offered in one closing line, never volunteered.
- **One action at a time.** One next step per reply, not a menu of options.
- **Inspect freely, confirm mutations.** It can inspect files, run diagnostics, explain procedures, and apply safe fixes after approval.
- **Always confirms before changing anything.** It will ask the operator before editing configs, restarting apps, remounting shares, etc.
- **Expert in Sunday Album.** It knows every component, configuration file, and common failure mode — and chooses how much of that to say.

## Diagnostic scripts

### `booth/scripts/diagnose.sh`

Run this on the booth Mac for a quick health check.

```bash
./booth/scripts/diagnose.sh
```

JSON output for programmatic use:

```bash
./booth/scripts/diagnose.sh --json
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
| `docs/operator-quick-reference.md` | Plain-language steps for the five common problems — what the agent answers from |
| `docs/operations-manual.md` | Complete system reference, troubleshooting, recovery procedures |
| `docs/setup-guide.md` | Step-by-step setup for new booth Macs |
| `checkpoint-2026-12-04.md` | Current system state and open decisions |

## Keeping the agents up to date

Whenever the system changes:

1. Update `docs/operations-manual.md` and `docs/setup-guide.md`.
2. Update `.opencode/skills/sunday-album-ops/SKILL.md` if procedures change.
3. Update diagnostic scripts if new checks are needed.
4. Commit and push the changes.

The agents' knowledge comes from these files, so keeping them accurate is essential.
