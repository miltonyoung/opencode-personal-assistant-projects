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

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Or download the macOS app from: https://ollama.com/download

### 1.2 Verify installation

```bash
ollama --version
```

You should see the Ollama version.

### 1.3 Pull a local model

Recommended options, from fastest to most capable:

```bash
# Fast, fits on 16GB Macs
ollama pull llama3.1

# Stronger coding and instruction following
ollama pull qwen2.5

# Good balanced option
ollama pull mistral
```

For best results with the support agent, try **Qwen 2.5 7B** first:

```bash
ollama pull qwen2.5
```

### 1.4 Test Ollama

```bash
ollama run qwen2.5
```

Ask a simple question like `What is 2 + 2?` to confirm it works. Type `/bye` to exit.

### 1.5 Keep Ollama running

Ollama runs as a background service. Make sure it starts automatically:

```bash
launchctl list | grep ollama
```

If you installed via the macOS app, it should already be a Login Item.

---

## Part 2: Install OpenChamber

### 2.1 Download OpenChamber

Install the OpenChamber app from: https://opencode.ai

(Use the macOS desktop app or follow the OpenCode docs for OpenChamber.)

### 2.2 Open a project pointing at the Sunday Album folder

1. Open OpenChamber.
2. Choose **Open Project** or **New Project**.
3. Select `/Users/sundayalbum/sunday-album-system/`.
4. OpenChamber should detect `opencode.jsonc` and load the `sunday-album-support` agent.

### 2.3 Verify the agent loaded

In OpenChamber, check that:
- The active agent is `sunday-album-support`
- The skill `sunday-album-ops` is loaded
- The model is set to `ollama/qwen2.5` (or whichever local model you pulled)

---

## Part 3: Configure the model

### 3.1 Using the local model

In OpenChamber settings or `opencode.jsonc`, set:

```json
{
  "models": {
    "local": {
      "provider": "ollama",
      "model": "qwen2.5"
    }
  }
}
```

### 3.2 Fallback to cloud model

If the local model is too slow or inaccurate during an event, switch to the cloud fallback:

```json
{
  "models": {
    "cloud": {
      "provider": "ollama",
      "model": "kimi-k2.7-code:cloud"
    }
  }
}
```

Note: `kimi-k2.7-code:cloud` requires internet access and the appropriate API/provider setup.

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
/Users/sundayalbum/sunday-album-system/support/scripts/diagnose-booth-mac.sh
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
