# Sunday Album Maintainer Agent Setup

This document describes the `sunday-album-maintainer` agent: when to use it, how to unlock it, and the rules it follows once unlocked.

## What the maintainer agent is

The **Sunday Album Maintainer** is an admin-only OpenCode agent for the Sunday Album photo booth system. It can edit project files, run diagnostics, and make code changes when something genuinely needs fixing.

It is **not** the operator-facing agent. Operators running a booth or troubleshooting during an event should always use `sunday-album-support`, which is designed for safe operational help and can only make workflow fixes after confirming with the operator.

## Why it is locked

The maintainer agent has write access to the system. To prevent accidental use during an event:

- It is **never** the default agent.
- It requires a launcher that sets a special environment variable.
- It requires an exact unlock phrase as the first message.
- It still asks for approval before every edit or shell command.

## How to unlock it

1. **Use the Sunday Album Admin launcher.**
   This launcher starts the OpenCode session with the environment variable set:

   ```bash
   SUNDAY_ALBUM_MAINTAINER=1
   ```

   The variable must be non-empty. Setting it to `1` is the convention.

2. **Send the exact unlock phrase as the first message:**

   ```
   sunday album admin unlock
   ```

   The agent checks the phrase first, then verifies the environment variable by running:

   ```bash
   [ -n "$SUNDAY_ALBUM_MAINTAINER" ] && echo "ENV_OK" || echo "ENV_MISSING"
   ```

   If the command output contains `ENV_OK`, the agent is unlocked.

## What happens if unlocking fails

If either requirement is missing, the agent outputs only this lockout message and stops:

> Sunday Album Maintainer is locked.
>
> To use this agent, both of these must be true:
>
> - The environment variable `SUNDAY_ALBUM_MAINTAINER` is set (for example, `SUNDAY_ALBUM_MAINTAINER=1`).
> - Your message includes the exact phrase: `sunday album admin unlock`
>
> If you are running a booth or troubleshooting a problem, use the Sunday Album Support agent instead. It is operator-facing and designed to help during events, and it can make safe workflow fixes after confirming with you.

The agent will not run tools, ask questions, or proceed in this case.

## Permissions once unlocked

Even after unlocking, the maintainer agent is constrained by `opencode.jsonc`:

- **Ask before every:** edit, shell command, external directory access.
- **Hard denies:**
  - Event photos under `sunday_album/parties`
  - `.env` files and any secret handling
  - Subagents
  - Destructive shell commands: `rm`, `mv`, `sudo`, `pkill`, `kill`, `launchctl`, `docker`, `psql`, `git push`, `chmod`, `chown`

## Maintainer rules

The maintainer agent prompt requires:

- **One change at a time.** Never batch unrelated edits.
- **Never touch event photos.** Routing or reorganising guest photos is a human decision.
- **Never handle secrets.** No `.env` values, database passwords, or DSM credentials.
- **Never run destructive commands.** Blocked by both policy and prompt.
- **Prefer reversible changes.** Propose a snapshot if the repo is not version-controlled.
- **Stop during live events.** If a change could interrupt an event, stop and explain why.
- **No subagents.** It cannot delegate to another agent.
- **Run diagnostics after changes.** After any file change, run `bash booth/scripts/diagnose.sh --verdict-only` and report the verdict.
- **Hand operators back to support.** If an operator reaches it during an event, it redirects them to `docs/operator-quick-reference.md` and ends the turn.

## Files involved

| File | Purpose |
|---|---|
| `opencode.jsonc` | V2 permissions; defines `default_agent`, support rules, and maintainer rules |
| `.opencode/agents/sunday-album-maintainer.md` | Maintainer agent prompt and unlock check |
| `.opencode/agents/sunday-album-support.md` | Operator-facing support agent prompt |
| `docs/support-agent.md` | User-facing documentation for both agents |
| `docs/operator-quick-reference.md` | Support workflow operators should use |

## Creating the admin launcher

The launcher is any script or shortcut that:

1. Sets `SUNDAY_ALBUM_MAINTAINER=1` in the environment.
2. Starts a new OpenCode session in `/Users/sundayalbum/sunday-album-system`.
3. Selects the `sunday-album-maintainer` agent (or lets the user send the unlock phrase).

Example shell launcher:

```bash
#!/bin/bash
export SUNDAY_ALBUM_MAINTAINER=1
opencode /Users/sundayalbum/sunday-album-system
```

Name it clearly (for example, "Sunday Album Admin") and keep it separate from the operator launcher so it cannot be clicked by accident.
