# Booth Mac Resources

Everything in this folder belongs on the booth Mac (`sundayalbum@192.168.0.221`).

## Typical installation path

```
/Users/sundayalbum/sunday-album-system/
```

The entire `booth/` folder can be copied as-is. The scripts inside reference home-directory paths (e.g. `~/.sunday_album`, `~/sunday_album`) rather than repo paths, so they work once the booth config is in place.

---

## Folder contents

| Path | Purpose |
|---|---|
| `capture-one/auto-tag-party.applescript` | Tags each tethered capture with the active party ID |
| `capture-one/export-unexported.applescript` | Exports unexported variants when the operator presses `⌘⇧E` |
| `watcher/sundayalbum-watcher.py` | Source for the `Sunday Album Photo Watcher.app` that routes JPEGs to the NAS |
| `watcher/setup.py` | py2app build script for `Sunday Album Photo Watcher.app` |
| `scripts/mount-smb-share.sh` | Mounts the Synology `sunday_album` SMB share at `~/sunday_album` |
| `scripts/diagnose.sh` | Read-only health check for the booth Mac |
| `config.example.json` | Template for `~/.sunday_album/config.json` |

---

## Quick setup (TL;DR)

Run these from `/Users/sundayalbum/sunday-album-system/` on the booth Mac.

```bash
# 1. Install dependencies
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install jq
curl -fsSL https://tailscale.com/install.sh | sh
pip3 install --user watchdog iptcinfo3 Pillow wxPython py2app

# 2. Configure booth
mkdir -p ~/.sunday_album
cp booth/config.example.json ~/.sunday_album/config.json
# Edit config.json with the correct booth_id and active_party_share_root

# 3. Mount the Synology SMB share
./booth/scripts/mount-smb-share.sh

# 4. Install Capture One scripts
mkdir -p ~/Library/Scripts/Capture\ One\ Scripts
osacompile -o "~/Library/Scripts/Capture One Scripts/Auto-Tag Party.scpt" \
  booth/capture-one/auto-tag-party.applescript
osacompile -o "~/Library/Scripts/Capture One Scripts/Export Unexported.scpt" \
  booth/capture-one/export-unexported.applescript
# In Capture One, bind Auto-Tag Party.scpt to Capture Done and Export Unexported.scpt to ⌘⇧E.

# 5. Build and launch the watcher app
python3 booth/watcher/setup.py py2app
mv "booth/watcher/dist/Sunday Album Photo Watcher.app" /Applications/
open "/Applications/Sunday Album Photo Watcher.app"

# 6. Verify everything
./booth/scripts/diagnose.sh
```

See [`docs/setup-guide.md`](../docs/setup-guide.md) for the full procedure and [`docs/operations-manual.md`](../docs/operations-manual.md) for troubleshooting.

---

## Key booth config files

### `~/.sunday_album/config.json`

```json
{
  "booth_id": "booth-1",
  "active_party_share_root": "/Users/sundayalbum/sunday_album/booth"
}
```

- `booth_id` must match the booth configured in the API/database.
- `active_party_share_root` must point to the `booth/` folder inside the mounted SMB share.

### `~/.sunday_album/watcher-config.json`

Created by the watcher app. Example:

```json
{
  "staging": "/Users/sundayalbum/Desktop/Sunday Album Staging"
}
```

The destination is hardcoded to `~/sunday_album/parties`. Only the staging folder is configurable.

### `~/.sunday_album/mount-sunday-album.sh`

Created by `scripts/mount-smb-share.sh`. This is the auto-mount helper added to Login Items.

---

## Operational commands

### Check booth health

```bash
./booth/scripts/diagnose.sh
```

### Remount the SMB share

```bash
~/.sunday_album/mount-sunday-album.sh
```

### Rebuild the watcher app

```bash
python3 booth/watcher/setup.py py2app
```
