# Booth Mac Resources

Everything in this folder belongs on the booth Mac (`sundayalbum@192.168.0.221`).

## Folder contents

| Path | Purpose |
|---|---|
| `capture-one/auto-tag-party.applescript` | AppleScript that tags each tethered capture with the active party ID |
| `capture-one/export-unexported.applescript` | AppleScript bound to `⌘⇧E` that exports unexported variants to staging |
| `watcher/sundayalbum-watcher.py` | Source for the `Sunday Album Photo Watcher.app` that routes JPEGs to the NAS |
| `watcher/setup.py` | py2app build script for `Sunday Album Photo Watcher.app` |
| `scripts/mount-smb-share.sh` | Mounts the Synology `sunday_album` SMB share at `~/sunday_album` |
| `scripts/diagnose.sh` | Read-only health check for the booth Mac |
| `config.example.json` | Template for `~/.sunday_album/config.json` |

## Typical installation path on the booth Mac

```
/Users/sundayalbum/sunday-album-system/
```

The entire `booth/` folder can be copied as-is. The scripts inside reference relative paths within this repo.

## Quick setup

1. Install dependencies: Homebrew, `jq`, Tailscale, Capture One.
2. Copy `config.example.json` to `~/.sunday_album/config.json` and edit it.
3. Run `scripts/mount-smb-share.sh` to store SMB credentials and mount the share.
4. Compile and install the Capture One scripts.
5. Build and launch the watcher app.
6. Run `scripts/diagnose.sh` to verify everything.

See `docs/setup-guide.md` for the full procedure and `docs/operations-manual.md` for troubleshooting.
