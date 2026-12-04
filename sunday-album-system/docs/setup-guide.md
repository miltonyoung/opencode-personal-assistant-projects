# Sunday Album Setup Guide

Step-by-step guide to setting up a new booth Mac from scratch and preparing for an event.

## Prerequisites

Before starting, you need:

- macOS machine (the booth Mac)
- Capture One 16.5.11.15 installed
- Tailscale account and the booth Mac added to the Sunday Album tailnet
- Synology NAS with `sunday_album` SMB share created
- Proxmox CTs 105 and 106 already provisioned (or a hosted API/DB)
- Sunday Album DSM user credentials (smb + api user, may be the same)

---

## Part 1: Install dependencies

### 1.1 Homebrew

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### 1.2 jq

```bash
brew install jq
```

### 1.3 Tailscale

Install Tailscale from `https://tailscale.com/download` and sign in with the correct tailnet.

Verify:

```bash
tailscale status
```

You should see `sundayalbum` and the tailnet devices (`gringotts`, `sundayalbum-db`, `sunday-album-app`).

### 1.4 Python dependencies for watcher

```bash
pip3 install --user watchdog iptcinfo3 Pillow wxPython py2app
```

If `wxPython` fails to build, install Xcode Command Line Tools first:

```bash
xcode-select --install
```

---

## Part 2: Configure the booth Mac

### 2.1 Create config directory

```bash
mkdir -p ~/.sunday_album
```

### 2.2 Create `~/.sunday_album/config.json`

Copy from repo template:

```bash
cp booth/config.example.json ~/.sunday_album/config.json
```

Edit it:

```json
{
  "booth_id": "booth-1",
  "active_party_share_root": "/Users/sundayalbum/sunday_album/booth"
}
```

Make sure `booth_id` matches the booth in the database/API.

### 2.3 Mount the Synology SMB share

Run the mount setup script from the repo:

```bash
cd /Users/sundayalbum/sunday-album-system
./booth/scripts/mount-smb-share.sh
```

You will be prompted for:
- SMB username (usually `sundayalbum`)
- SMB password

This script:
- Stores credentials in macOS Keychain
- Writes `~/.sunday_album/mount-sunday-album.sh`
- Mounts `~/sunday_album`
- Adds the mount helper to Login Items

Verify:

```bash
mount | grep sunday_album
ls ~/sunday_album
```

You should see `booth` and `parties` folders.

---

## Part 3: Install Capture One scripts

### 3.1 Create scripts folder

```bash
mkdir -p ~/Library/Scripts/Capture\ One\ Scripts
```

### 3.2 Compile and copy scripts

From the repo:

```bash
osacompile -o "~/Library/Scripts/Capture One Scripts/Auto-Tag Party.scpt" booth/capture-one/auto-tag-party.applescript
osacompile -o "~/Library/Scripts/Capture One Scripts/Export Unexported.scpt" booth/capture-one/export-unexported.applescript
```

### 3.3 Bind Auto-Tag script to Capture Done

1. Open Capture One.
2. Go to **Capture → Scripts → Capture Done** (or similar script trigger).
3. Select `Auto-Tag Party.scpt`.
4. Restart Capture One.

### 3.4 Bind Export script to hotkey

1. Open **System Settings → Keyboard → Keyboard Shortcuts → App Shortcuts**.
2. Add a shortcut for Capture One:
   - Menu title: `Export Unexported`
   - Shortcut: `⌘⇧E`
3. Alternatively, use Capture One's built-in script menu.

---

## Part 4: Configure Capture One

### 4.1 Create a process recipe for Sunday Album exports

1. Open the **Process Recipes** panel.
2. Create a new recipe named `Sunday Album JPEG`.
3. Format: **JPEG**
4. Quality: **90–100** (full-resolution)
5. Output Location: **Root Folder**
6. Root Folder: `/Users/sundayalbum/Desktop/Sunday Album Staging`
7. Sub Folder: leave blank
8. Ensure **Scale** is set to **Fixed** or **100%** (do not resize)
9. Metadata: include keywords (needed for `party-<id>`)
10. Enable this recipe (checkmark)

**Important:** The output folder must be **local**, not on the SMB mount. Capture One's `process` AppleScript command fails with SMB output folders.

### 4.2 Create the staging folder

```bash
mkdir -p "/Users/sundayalbum/Desktop/Sunday Album Staging"
```

### 4.3 Disable keyword inheritance

To prevent new captures from inheriting the previous party's keyword:

1. Go to **Capture → Next Capture Adjustments**.
2. Make sure **Keywords** is **unchecked**.
3. Check other settings as needed (Crop, Rating, etc.).

### 4.4 Test the auto-tag script

1. Start a test party session from the iPad.
2. Take a tethered shot.
3. Look for the notification: "Tagged 1 variant(s) with party-<id>".
4. Check the newest variant's keywords panel for `party-<id>`.

---

## Part 5: Build and install the watcher app

### 5.1 Build the app

From the repo:

```bash
cd /Users/sundayalbum/sunday-album-system
python3 booth/watcher/setup.py py2app
```

This creates `dist/Sunday Album Photo Watcher.app`.

### 5.2 Move to Applications or Desktop

For system-wide use:

```bash
mv "dist/Sunday Album Photo Watcher.app" /Applications/
```

Or keep on the Desktop for a specific operator account.

### 5.3 First launch

1. Open `Sunday Album Photo Watcher.app`.
2. Select the **Staging folder**: `/Users/sundayalbum/Desktop/Sunday Album Staging`
3. The destination is fixed to `/Users/sundayalbum/sunday_album/parties`.
4. Click **Start Watcher**.
5. Check `~/.sunday_album/watcher.log` for activity.

### 5.4 Add to Login Items

1. Open **System Settings → General → Login Items**.
2. Add `Sunday Album Photo Watcher.app`.

---

## Part 6: iPad setup

1. Install Tailscale on the iPad.
2. Sign in to the same tailnet.
3. Open Safari and navigate to `http://sunday-album-app.tail006229.ts.net`.
4. Bookmark the page or add to Home Screen.

---

## Part 7: End-to-end test

### 7.1 Create a test party

On the iPad:
1. Tap **+ New Party**.
2. Enter party name and email.
3. Tap **Start Session**.
4. Note the party ID shown on screen.

### 7.2 Verify active_party.txt

On the booth Mac:

```bash
cat ~/sunday_album/booth/booth-1/active_party.txt
```

It should match the party ID.

### 7.3 Tether and tag

1. Connect camera and tether a test shot.
2. Wait for auto-tag notification.
3. Confirm the variant has keyword `party-<id>`.

### 7.4 Export

1. Select the test variant.
2. Press `⌘⇧E`.
3. Check the staging folder: a JPEG should appear.

### 7.5 Verify watcher copy

Check the party folder:

```bash
ls ~/sunday_album/parties/<party_id>/
```

The JPEG should be there.

### 7.6 Verify share link

1. On the iPad, tap the **QR** button for the test party (or wait if a session is active).
2. Scan the QR code with a phone.
3. The link should load the File Station share.
4. Download the test photo.

### 7.7 Clean up test data

After testing, delete the test party from the iPad UI and remove test photos from `~/sunday_album/parties/`.

---

## Part 8: Day-of-event final checks

Before guests arrive:

- [ ] Tailscale running on all devices
- [ ] SMB share mounted on booth Mac
- [ ] Capture One open with correct session
- [ ] Scripts installed and bound
- [ ] Export recipe enabled and pointing to local staging
- [ ] Watcher running
- [ ] iPad loaded and logged in to Tailscale
- [ ] API health check passes
- [ ] Test party + share link works

---

## Troubleshooting setup issues

See `docs/operations-manual.md` for detailed troubleshooting.
