# Sunday Album Agents — Architecture & Operations

This document records how the Sunday Album AI agents are wired together, where the files live, how permissions are enforced, and how to verify that everything works.

## The two agents

| Agent | File | Audience | Default? | Can edit files? |
|---|---|---|---|---|
| `sunday-album-support` | `.opencode/agents/sunday-album-support.md` | Booth operators | Yes | Only after asking; hard-denies photos, secrets, and destructive commands |
| `sunday-album-maintainer` | `.opencode/agents/sunday-album-maintainer.md` | Owner / on-call tech | Never | Only after asking; requires environment unlock phrase |

Both agents run on the booth Mac inside OpenChamber, using a local Ollama model (`qwen2.5`) with `kimi-k2.7-code:cloud` as a cloud fallback.

## File layout

```text
sunday-album-system/
├── opencode.jsonc                          # OpenCode V2 project config
├── .opencode/
│   ├── agents/
│   │   ├── sunday-album-support.md         # Operator-facing system prompt
│   │   └── sunday-album-maintainer.md      # Admin agent system prompt + unlock
│   └── skills/
│       └── sunday-album-ops/
│           └── SKILL.md                    # Detailed procedures and diagnostics
├── docs/
│   ├── support-agent.md                    # User guide for operators and owners
│   ├── maintainer-agent-setup.md           # How to unlock the maintainer agent
│   ├── operator-quick-reference.md         # Plain-language event-day steps
│   └── agents-architecture.md              # This file
└── booth/scripts/
    ├── diagnose.sh                         # Health check / verdict script
    └── mount-smb-share.sh                  # Reconnect photo drive
```

## How the project loads in OpenChamber

1. OpenChamber opens `/Users/sundayalbum/sunday-album-system/` as a workspace.
2. It reads `opencode.jsonc` at the project root.
3. `default_agent` is set to `sunday-album-support`, so every new chat starts with the support agent.
4. `model` is set to `ollama/qwen2.5`, so the chat defaults to the local model.
5. The support agent file and the skill file are auto-discovered under `.opencode/`.
6. The skill content is also listed in `instructions` so its detailed procedures are always loaded into the conversation context.

## Model selection

Default in `opencode.jsonc`:

```jsonc
"model": "ollama/qwen2.5"
```

To switch during a chat, use the model selector in OpenChamber:

- `ollama/qwen2.5` — local, works offline, default.
- `ollama/kimi-k2.7-code:cloud` — cloud fallback; requires signing in to Ollama once.
- Built-in free OpenChamber model (e.g., `Big Pickle`) — works without Ollama, but answers may be shallow.

## Permission model

OpenCode V2 permissions are ordered rules; the last match wins.

### Support agent (top-level rules)

- `edit`, `shell`, and `external_directory` default to **ask**.
- `subagent`, editing `sunday_album/parties/**`, and editing `.env*` are **denied**.
- Read access is **allowed** everywhere.
- Read-only diagnostic commands (`ls`, `cat`, `tail`, `mount`, `pgrep`, `which`, `ps`) are **allowed**.
- Recovery scripts (`diagnose.sh`, `mount-smb-share.sh`) are **allowed** after the agent confirms with the operator.

### Maintainer agent (agent-specific override)

- Same ask-before-change defaults as support.
- Same hard denials for photos, secrets, subagents, and destructive shell commands.
- Extra denials for `rm`, `mv`, `sudo`, `pkill`, `kill`, `launchctl`, `docker`, `psql`, `git push`, `chmod`, `chown`.
- One allow rule for the read-only env verification command used in the unlock check.

## Unlocking the maintainer agent

The maintainer agent is gated by two independent checks:

1. The session must be launched with `SUNDAY_ALBUM_MAINTAINER=1` in the environment.
2. The first user message must be exactly:

   ```text
   sunday album admin unlock
   ```

If either check fails, the agent prints a lockout message and stops. It does not run tools or ask questions.

Example launcher:

```bash
#!/bin/bash
export SUNDAY_ALBUM_MAINTAINER=1
open -a /Users/sundayalbum/Applications/OpenChamber.app /Users/sundayalbum/sunday-album-system/
```

See `docs/maintainer-agent-setup.md` for the full procedure.

## How knowledge reaches the model

There are three knowledge layers:

1. **Agent prompt** — the Markdown body of `.opencode/agents/sunday-album-support.md` becomes the system prompt. It defines the agent's identity, tone, safety rules, and diagnostic workflow.
2. **Instructions** — `opencode.jsonc` points to `.opencode/skills/sunday-album-ops/SKILL.md` as an instruction file. Its detailed procedures and command reference are loaded into the context.
3. **Skill** — the same file is also auto-discovered as a skill under `.opencode/skills/`. It can be loaded on demand by agent or user with `@sunday-album-ops`.

This redundancy ensures the detailed operational knowledge is available even if one loading path fails.

## Testing the support agent

1. In OpenChamber, make sure the workspace selector shows `sunday-album-system`.
2. Start a **new chat**.
3. Confirm the model selector shows `ollama/qwen2.5`.
4. Ask:

   > "How does the Sunday Album photo flow work?"

Expected answer: it should describe tether → tag → export → watcher → NAS → QR code, using operator language.

If it asks whether Sunday Album is a music album, one of these is wrong:

- The workspace is not `sunday-album-system`.
- The model selector is on a generic model like `Big Pickle`.
- `opencode.jsonc` did not load (check for JSONC syntax errors).

## Testing the maintainer agent

1. Quit OpenChamber.
2. From Terminal, run:

   ```bash
   export SUNDAY_ALBUM_MAINTAINER=1
   open -a /Users/sundayalbum/Applications/OpenChamber.app /Users/sundayalbum/sunday-album-system/
   ```

3. Start a new chat.
4. Type exactly:

   ```text
   sunday album admin unlock
   ```

Expected: the agent replies `Sunday Album Maintainer unlocked.` and waits.

## Troubleshooting

### Agent doesn't know Sunday Album

- Verify the workspace is `sunday-album-system`.
- Verify the model is `ollama/qwen2.5` (not `Big Pickle`).
- Restart OpenChamber to reload `opencode.jsonc`.
- Check `opencode.jsonc` for JSONC syntax errors.

### Local model not available

- Verify Ollama is running: `curl http://localhost:11434`.
- Verify `qwen2.5` is pulled: `ollama list`.
- Check the watcher / LaunchAgent logs in `~/Library/Logs/ollama.log`.

### Cloud fallback requires sign-in

`kimi-k2.7-code:cloud` needs a one-time Ollama login on the booth Mac:

```bash
ollama login
```

Then approve the connection in the browser link it prints.

### Maintainer won't unlock

- Confirm the env variable is set in OpenChamber's process environment.
- Confirm the first message is exactly `sunday album admin unlock`.
- The verification command is pre-allowed only for that exact string.

## Keeping this up to date

Whenever the Sunday Album system changes:

1. Update `docs/operations-manual.md` and `docs/setup-guide.md`.
2. Update `.opencode/skills/sunday-album-ops/SKILL.md` if procedures change.
3. Update `booth/scripts/diagnose.sh` if new checks are needed.
4. Update this file if the agent wiring or permissions change.
5. Commit and sync to the booth Mac.
