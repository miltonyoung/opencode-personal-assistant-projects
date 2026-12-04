# Ollama + OpenChamber Setup on Booth Mac

This guide sets up the Sunday Album Support Agent to run locally on the booth Mac using Ollama and OpenChamber.

## Goal

- Install **Ollama** and a free local model on the booth Mac.
- Install **OpenChamber** and point it at `/Users/sundayalbum/sunday-album-system/`.
- Load the `sunday-album-support` agent.
- Verify the agent can answer questions and run diagnostics.

---

## Prerequisites

- macOS machine (the booth Mac)
- Internet access for initial downloads
- Sunday Album system folder copied to `/Users/sundayalbum/sunday-album-system/`
- Tailscale installed and the booth Mac on the Sunday Album tailnet

---

## Part 1: Install Ollama

### 1.1 Download and install

Option A — command-line installer:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

The installer will ask for your Mac password so it can add the `ollama` command to `/usr/local/bin`.
If you do not have the password handy, the app is still installed to `/Applications/Ollama.app` and you can add it to your PATH manually:

```bash
mkdir -p ~/.local/bin
cat > ~/.local/bin/ollama <<'EOF'
#!/bin/sh
exec "/Applications/Ollama.app/Contents/Resources/ollama" "$@"
EOF
chmod +x ~/.local/bin/ollama
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

Option B — download the macOS app from: https://ollama.com/download

### 1.2 Verify installation

```bash
ollama --version
```

You should see the Ollama version. If you see "command not found", make sure `~/.local/bin` (or `/usr/local/bin`) is on your PATH.

### 1.3 Pull a local model

Recommended options, from fastest to most capable:

```bash
# Fast, fits on 16GB Macs
ollama pull llama3.1

# Stronger coding and instruction following (Qwen 2.5 7B, ~4.7 GB)
ollama pull qwen2.5

# Good balanced option
ollama pull mistral
```

For best results with the support agent, try **Qwen 2.5 7B** first:

```bash
ollama pull qwen2.5
```

> **Note:** `qwen2.5` without a tag pulls the 7B model. It is about 4.7 GB and needs at least 8 GB of RAM (ideally 16 GB). Download time is roughly 10 minutes on a 50 Mbps connection.

### 1.4 Test Ollama

```bash
ollama run qwen2.5
```

Ask a simple question like `What is 2 + 2?` to confirm it works. Type `/bye` to exit.

### 1.5 Keep Ollama running

Ollama runs as a background service. If you installed via the macOS app and opened it once normally, it should start automatically as a Login Item.

To verify the server is running:

```bash
curl http://localhost:11434
```

If you started it manually from the command line and want it to survive reboots, open the Ollama app once from the Dock or Launchpad. This registers it as a Login Item.

To check Login Items:

```bash
launchctl list | grep ollama
```

---

## Part 2: Install OpenChamber

### 2.1 Download OpenChamber

Download the OpenChamber desktop app from: https://openchamber.dev/download

For an Apple Silicon Mac (M1/M2/M3/M4):

```bash
brew install --cask openchamber
```

Or download the DMG directly:

```bash
curl -fsSL -o ~/Downloads/OpenChamber-mac-arm64.dmg   https://downloads.openchamber.dev/desktop/stable/OpenChamber-2.8.2-mac-arm64.dmg
```

Then open the DMG and drag `OpenChamber.app` to `~/Applications` or `/Applications`.

### 2.2 Open a project pointing at the Sunday Album folder

1. Open OpenChamber.
2. Choose **Open Project** or **New Project**.
3. Select `/Users/sundayalbum/sunday-album-system/`.
4. OpenChamber should detect `opencode.jsonc` and load the `sunday-album-support` agent.

You can also open it from the command line:

```bash
open -a OpenChamber /Users/sundayalbum/sunday-album-system/
```

### 2.3 Verify the agent loaded

In OpenChamber, check that:
- The active workspace is `sunday-album-system`
- The active agent is `sunday-album-support`
- The model selector is set to `ollama/qwen2.5` (or whichever local model you pulled)
- A second admin agent, `sunday-album-maintainer`, is available but never selected by default

---

## Part 3: Configure the model

### 3.1 Using the local model

The `opencode.jsonc` in the Sunday Album repo defaults to the local model:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "model": "ollama/qwen2.5",
  "default_agent": "sunday-album-support"
}
```

In OpenChamber, start a new chat and select `ollama/qwen2.5` from the model selector.

### 3.2 Fallback to cloud model

If the local model is too slow or inaccurate during an event, switch to the cloud fallback in the model selector:

```text
ollama/kimi-k2.7-code:cloud
```

This requires a one-time Ollama sign-in on the booth Mac:

```bash
ollama login
```

Then approve the connection in the browser link it prints. If you do not want to sign in, the built-in free model shown in OpenChamber (e.g., `Big Pickle`) is also a valid fallback for basic questions.

---

## Part 4: Test the support agent

### 4.1 Basic knowledge test

Ask the agent:

> "How does the Sunday Album photo flow work from Capture One to the guest?"

Expected response: It should explain tether → tag → export → watcher → NAS → QR code.

### 4.2 Diagnostic test

Ask the agent:

> "Run a health check on this booth Mac"

It should run or guide you to run:

```bash
/Users/sundayalbum/sunday-album-system/booth/scripts/diagnose.sh
```

### 4.3 Troubleshooting test

Ask the agent:

> "My Capture One export hotkey fails with error -43. What's wrong?"

Expected response: It should identify that the export recipe output folder is on the SMB mount and tell you to move it to a local staging folder.

---

## Part 5: Day-of-event usage

### How the operator opens it

1. Open OpenChamber on the booth Mac.
2. The Sunday Album project should already be loaded.
3. Type a question or describe the problem.

### Example prompts

- "Why aren't photos showing up in the party folder?"
- "How do I start a new party session?"
- "The QR code isn't loading. What's wrong?"
- "Is the watcher app running?"
- "How do I remount the Synology share?"
- "Walk me through exporting photos"

### Important reminders for the operator

- The agent is **read-only by default**.
- If it suggests a fix that changes something, it will ask for approval.
- **Do not approve changes unless you understand and agree with them.**
- For urgent fixes, the agent may ask you to run a command in Terminal. Review it before running.

---

## Part 6: Troubleshooting Ollama/OpenChamber

### Ollama model is slow

- Try a smaller model: `ollama pull llama3.1`
- Close other apps on the booth Mac
- Ensure the Mac has at least 16GB RAM

### Ollama won't start

```bash
ollama serve
```

If you see a port conflict, check what is using port 11434:

```bash
lsof -i :11434
```

### OpenChamber can't connect to Ollama

1. Verify Ollama is running: `curl http://localhost:11434`
2. Check OpenChamber settings for the Ollama base URL (usually `http://localhost:11434`)
3. Try restarting Ollama and OpenChamber

### Agent doesn't know something

The agent's knowledge comes from:
- `docs/operations-manual.md`
- `docs/setup-guide.md`
- `.opencode/skills/sunday-album-ops/SKILL.md`
- `.opencode/agents/sunday-album-support.md`

Update these files if the system changes, then reload the project in OpenChamber.

---

## Part 7: Security note

- The local model keeps all conversation on the booth Mac.
- If using the cloud fallback, troubleshooting data may leave the machine.
- Always delete `.env` files from the booth Mac copy before events. Use `.env.example` templates instead.
