# Sunday Album Photo Routing Plan — Option 1

End-to-end workflow for tethered Sunday Album shoots at Skateland Chandler (deployed via Roller Skate Stories): Capture One export → party-aware routing → Synology NAS folders → DSM shared-folder links for guests.

## Goal

During a Skateland event with multiple birthday parties, every Sunday Album photo is:

1. Captured tethered into Capture One on the operator's Mac.
2. Tagged with the active party ID as it arrives.
3. Exported on demand with a hotkey.
4. Copied into a party-specific folder on the Synology NAS.
5. Shared with the party host via a DSM File Station shared-folder link.

## Platform & versions

- macOS operator laptop
- Capture One 16.5.11.15
- Synology NAS reachable over the network (same LAN / Tailscale / VPN)
- DSM File Station shared-folder links enabled

## Workflow overview

```
Tethered camera
      ↓
Capture One on Mac
      ↓
Background script reads active_party.txt and tags variant with keyword party-<id>
      ↓
Operator presses export hotkey
      ↓
Capture One exports unexported variants to local staging folder
      ↓
File watcher detects new exports
      ↓
Watcher reads party keyword from embedded IPTC metadata
      ↓
Watcher copies files to NAS: /events/<event-date>/<party-id>/
      ↓
Operator creates DSM File Station shared link for each party folder
      ↓
Host receives download link
```

## Components

### 1. Check-in web app (existing)

The existing Sunday Album check-in system already maintains party sessions. We extend it to write a tiny plain-text file on the operator Mac.

**New behavior:**
- When a guest starts a booth session, the app writes the active party ID to `active_party.txt`.
- When the session ends, the app clears the file (or writes `none`).

**File contract:** SMB-mounted file, per-booth path `/Volumes/sunday_album/booth/<booth_id>/active_party.txt`.
The Synology `sunday_album` share on `gringotts.tail006229.ts.net` must be auto-mounted on the booth Mac at startup via Tailscale. The same share holds both the signal files and the routed photo folders. Each booth has its own `active_party.txt` so multiple booths can operate independently.

```
smith-party-001
```

Rules:
- One party ID per line, first non-empty line wins.
- Party IDs are URL-safe and filesystem-safe: lowercase, letters, numbers, hyphens.
- File is overwritten atomically (write temp, rename).
- Lives on the Synology SMB share so the iPad and the tether Mac both see the same signal.
- Mount point must be available before Capture One and the API start.

**iPad access:** The iPad can read the same file via an SMB file manager app, or (preferred) query the API `/sessions/active` endpoint which returns the current party from the database.

### 2. Capture One background keyword script

An AppleScript placed in `~/Library/Scripts/Capture One Scripts/Background Scripts/`.

**Trigger:** `CO_CaptureDone(rawFilePath)` fires on every tethered capture.

**Behavior:**
1. Reads `active_party.txt`.
2. If a party ID is present, applies keyword `party-<id>` to the new variant.
3. If no party is active, applies keyword `party-unassigned`.
4. Also applies the original `exported` keyword only when actually exported (handled by export script).

**Capture One recipe requirement:**
- Every enabled Process Recipe must include keywords in exported metadata.
- Metadata tab → Keywords → Default or All keywords.

### 3. Manual export hotkey script

A foreground AppleScript bound to a keyboard shortcut via Capture One Scripts menu + macOS App Shortcuts.

**Behavior:**
1. Iterates all variants in the current Capture One collection.
2. Skips variants already tagged `exported`.
3. For each remaining variant, adds keyword `exported`, then calls `process` to export using enabled recipes.
4. Logs/exported files land in the Capture One staging folder.

### 4. File watcher / router

A small Python program that runs during the event. It can run on the Mac or on a lightweight helper device.

**Input:** Capture One staging folder.
**Output:** Party folders on the Synology NAS.

**Behavior:**
1. Watches staging folder (filesystem events or polling).
2. For each new exported file, reads embedded IPTC keywords.
3. Finds keyword starting with `party-`.
4. Determines destination path: `\\gringotts.tail006229.ts.net\sunday_album\events\<event-date>\<party-id>\`.
5. Creates folder if needed.
6. Copies file (leaves staging copy intact for safety).
7. Logs every copy to a local CSV: timestamp, filename, party ID, source path, destination path.

**Dependencies:** Python, `watchdog`, `Pillow` or `iptcinfo3` for keyword reading.

### 5. Synology NAS destination layout

```
/sunday_album/
  /events/
    /2026-12-15-skateland/
      /smith-party-001/
        IMG_001.jpg
        IMG_002.jpg
      /jones-party-002/
        IMG_003.jpg
      /unassigned/
        IMG_004.jpg
```

Each event gets its own dated folder. Each party gets a subfolder. Photos without a party tag land in `unassigned/`.

### 6. DSM File Station shared links

Once the event is over and folders are populated, the operator (or a helper script) creates shared-folder links in DSM File Station:

1. Open DSM File Station.
2. Right-click a party folder.
3. **Share** → create shared link.
4. Copy the link and send it to the party host.

For Option 1 this step is manual. A future upgrade can call the DSM API to generate links automatically.

## Files to create / update

### New files

```
~/Library/Scripts/Capture One Scripts/
├── Export Unexported.scpt              # manual hotkey (updated)
└── Background Scripts/
    └── Auto Tag Party.scpt             # background capture handler (renamed/updated)

/Volumes/sunday_album/                  # SMB share mounted at startup
├── booth/                              # per-booth active-party signal files
│   └── booth-1/
│       └── active_party.txt
└── events/                             # routed photo folders

~/Documents/SundayAlbum/
├── sunday-album-watcher.py             # file watcher/router (deferred)
└── watcher.log                         # runtime log
```

### Source files in repo

```
opencode-personal-assistant-projects/sunday-album-system/
├── docs/plans/photo-routing-plan.md               # this plan
├── auto-tag-party.applescript          # background keyword script source
├── booth/capture-one/export-unexported.applescript       # manual export script source
├── docs/plans/capture-one-auto-export-plan.md     # original research notes
├── db/                                 # database docs and schema
├── api/                                # FastAPI check-in service
└── watcher/                            # file watcher / router (future)
```

## Draft script — Auto Tag Party (background)

```applescript
(*
  On every tethered capture, read active_party.txt from the SMB share and tag the variant
  with a party keyword. Falls back to party-unassigned if none active.
*)

property boothID : "booth-1"
property partyFile : "/Volumes/sunday_album/booth/" & boothID & "/active_party.txt"

on CO_CaptureDone(rawFilePath)
	set partyID to readActiveParty()
	
	tell application "Capture One"
		tell front document
			set targetVariants to {}
			repeat with v in variants
				try
					if POSIX path of (image file of parent image of v as alias) is rawFilePath then
						set end of targetVariants to v
					end if
				end try
			end repeat
			
			if (count of targetVariants) is 0 then
				display notification "Could not find variant for " & rawFilePath with title "Sunday Album Party Tag"
				return
			end if
			
			repeat with v in targetVariants
				tell v to make keyword with properties {name:"party-" & partyID}
			end repeat
		end tell
	end tell
end CO_CaptureDone

on readActiveParty()
	try
		set fileText to do shell script "cat " & quoted form of partyFile & " 2>/dev/null || true"
		set cleanText to do shell script "echo " & quoted form of fileText & " | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' | grep -v '^$' | head -n 1"
		if cleanText is "" then
			return "unassigned"
		end if
		return cleanText
	on error
		return "unassigned"
	end try
end readActiveParty
```

## Draft script — Export Unexported (manual hotkey)

```applescript
(*
  Export all unexported variants in the current collection.
  Adds keyword "exported" and processes each using enabled recipes.
*)

use AppleScript version "2.4"
use scripting additions

tell application "Capture One"
	tell front document
		set currentVariants to variants of current collection
		set unexportedVariants to {}
		
		repeat with v in currentVariants
			set kwNames to {}
			repeat with kw in keywords of v
				set end of kwNames to name of kw
			end repeat
			
			if kwNames does not contain "exported" then
				set end of unexportedVariants to v
			end if
		end repeat
		
		set exportCount to count of unexportedVariants
		
		if exportCount is 0 then
			display notification "No unexported photos found." with title "Export Unexported"
			return
		end if
		
		repeat with v in unexportedVariants
			tell v to make keyword with properties {name:"exported"}
			set rawPath to POSIX path of (image file of parent image of v as alias)
			set batchID to process rawPath
			if batchID starts with "ERROR" then
				display notification batchID with title "Export Error"
			end if
		end repeat
		
		display notification "Queued " & exportCount & " photo(s) for export." with title "Export Unexported"
	end tell
end tell
```

## Draft watcher script

```python
#!/usr/bin/env python3
"""
Sunday Album Watcher — Option 1

Watches a local staging folder for new exports, reads the party keyword
from IPTC metadata, and copies files to a Synology NAS party folder.
"""

import os
import shutil
import time
from datetime import datetime
from pathlib import Path

from PIL import Image
from PIL.ExifTags import TAGS
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

STAGING_DIR = Path("/Users/operator/Pictures/SundayAlbum Staging")
NAS_ROOT = Path("/Volumes/sunday_album/events")
EVENT_DATE = "2026-12-15-skateland"
LOG_FILE = Path("~/Documents/SundayAlbum/watcher.log").expanduser()


def read_keywords(path: Path) -> list[str]:
    keywords = []
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            if exif:
                for tag_id, value in exif.items():
                    tag = TAGS.get(tag_id, tag_id)
                    if tag == "XPKeywords" and isinstance(value, bytes):
                        keywords.extend(value.decode("utf-16le").strip("\x00").split(";"))
        # Fallback: try IPTC-IIM via iptcinfo3 if installed
        try:
            from iptcinfo3 import IPTCInfo

            info = IPTCInfo(str(path), force=True)
            for kw in info.get("keywords", []):
                if isinstance(kw, bytes):
                    kw = kw.decode("utf-8", errors="ignore")
                keywords.append(kw)
        except Exception:
            pass
    except Exception as e:
        print(f"Error reading keywords from {path}: {e}")
    return keywords


def party_id_from_keywords(keywords: list[str]) -> str:
    for kw in keywords:
        if kw.startswith("party-"):
            return kw[len("party-") :]
    return "unassigned"


def log_copy(src: Path, dst: Path, party_id: str):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a") as f:
        f.write(
            f"{datetime.now().isoformat()},{src},{dst},{party_id}\n"
        )


class ExportHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        self.route_file(Path(event.src_path))

    def route_file(self, src: Path):
        # Wait briefly for Capture One to finish writing
        time.sleep(0.5)
        keywords = read_keywords(src)
        party_id = party_id_from_keywords(keywords)
        dst_dir = NAS_ROOT / EVENT_DATE / party_id
        dst_dir.mkdir(parents=True, exist_ok=True)
        dst = dst_dir / src.name
        shutil.copy2(src, dst)
        log_copy(src, dst, party_id)
        print(f"Copied {src.name} → {dst}")


def main():
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    observer = Observer()
    observer.schedule(ExportHandler(), str(STAGING_DIR), recursive=False)
    observer.start()
    print(f"Watching {STAGING_DIR} ...")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    main()
```

## Installation steps

### Capture One side

1. Ensure Scripts menu is visible:
   - Capture One → Preferences → Plugins / Scripts → Show Scripts menu.
2. Create folders:
   ```bash
   mkdir -p "~/Library/Scripts/Capture One Scripts/Background Scripts"
   mkdir -p "~/Documents/SundayAlbum"
   ```
3. Compile and install scripts:
   - `auto-tag-party.applescript` → `Background Scripts/Auto Tag Party.scpt`
   - `booth/capture-one/export-unexported.applescript` → `Capture One Scripts/Export Unexported.scpt`
4. Restart Capture One so background scripts load.
5. Bind hotkey:
   - System Settings → Keyboard → Keyboard Shortcuts → App Shortcuts.
   - Add shortcut for Capture One with menu title exactly `Export Unexported`.
6. Configure Process Recipes to include keywords in metadata.

### Check-in web app side

1. Add `active_party.txt` writer to the existing check-in app.
2. Ensure atomic write (temp file + rename).
3. Clear file when no session is active.

### Watcher side

1. Install dependencies:
   ```bash
   pip install pillow watchdog iptcinfo3
   ```
2. Mount Synology NAS share on the booth Mac and on CT 106:
   ```bash
   mkdir -p /Volumes/sunday_album
   mount_smbfs //username@gringotts.tail006229.ts.net/sunday_album /Volumes/sunday_album
   ```
3. Update `NAS_ROOT` and `EVENT_DATE` in `sunday-album-watcher.py`.
4. Update `STAGING_DIR` to match Capture One's recipe output folder.
5. Run the watcher before the event starts.

### Auto-mount SMB share at startup

Add a login item or LaunchAgent on the booth Mac so `/Volumes/sunday_album` is mounted automatically. Replace `<username>` and `<password>` with the Synology service-account credentials.

**Option A: Login item (simple)**

Create an AppleScript application:
```applescript
do shell script "mkdir -p /Volumes/sunday_album; mount_smbfs //<username>:<password>@gringotts.tail006229.ts.net/sunday_album /Volumes/sunday_album"
```

Save as `Mount Sunday Album.app` and add it to:
- System Settings → General → Login Items → Open at Login

**Option B: LaunchAgent (preferred for reliability)**

Create `~/Library/LaunchAgents/local.sundayalbum.mount.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>local.sundayalbum.mount</string>
    <key>RunAtLoad</key>
    <true/>
    <key>StandardErrorPath</key>
    <string>/tmp/sundayalbum-mount.err</string>
    <key>StandardOutPath</key>
    <string>/tmp/sundayalbum-mount.out</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/sh</string>
        <string>-c</string>
        <string>mkdir -p /Volumes/sunday_album && mount_smbfs //<username>:<password>@gringotts.tail006229.ts.net/sunday_album /Volumes/sunday_album</string>
    </array>
</dict>
</plist>
```

Load it:
```bash
launchctl load ~/Library/LaunchAgents/local.sundayalbum.mount.plist
```

For security, store credentials in the macOS Keychain and use a helper script instead of embedding the password in the plist. Documented as a future hardening step.

### Synology side

1. Create shared folder `sunday_album` on Synology `gringotts.tail006229.ts.net` if it does not exist.
2. Create subfolder `events` for all Sunday Album events.
3. Ensure the operator/service account has read/write permission.
4. Enable Tailscale and confirm `gringotts.tail006229.ts.net` resolves from the booth Mac.
5. Enable File Station shared links:
   - Control Panel → File Station → Shared Links.

## Operational workflow during an event

1. **Before guests arrive:**
   - Set up Capture One tethering.
   - Start the check-in web app on the booth tablet.
   - Start the file watcher on the operator Mac.
   - Confirm NAS mount is active.

2. **When a guest starts a booth session:**
   - Operator or guest selects their party in the check-in app.
   - `active_party.txt` updates to the party ID.

3. **During capture:**
   - Guest triggers the camera.
   - Photo lands in Capture One.
   - Background script tags it with `party-<id>`.

4. **Periodically, or when a batch is ready:**
   - Operator presses the export hotkey.
   - Capture One exports unexported photos to the staging folder.

5. **Watcher routes files:**
   - New exports are copied to `NAS:/sunday_album/events/<event-date>/<party-id>/`.

6. **After the event:**
   - Review `unassigned/` folder and route any missed photos.
   - Create DSM File Station shared links for each party folder.
   - Send links to hosts.

## Open questions to finalize before building

1. ✅ Active-party fallback: `party-unassigned`.
2. ✅ Watcher action: **move** files from staging.
3. ✅ NAS hostname and share name: `gringotts.tail006229.ts.net` / `sunday_album`.
4. ✅ Event date: manual event slug configured in watcher/API.
5. ✅ Active party file: per-booth text file on SMB share at `/Volumes/sunday_album/booth/<booth_id>/active_party.txt`, written by CT 106 app and read by booth Mac AppleScript.
6. Does the operator want a simple GUI/notification when the watcher moves files?

## Next actions

1. Provision CT 105 `sundayalbum-db` and CT 106 `sunday-album-app`.
2. Run `infrastructure/init-db.sql` on CT 105, then apply migrations `002` through `005` from `db/migrations/` in order.
3. Build the minimal web UI for the check-in service.
4. Build and test the watcher script with sample JPEGs.
5. Test SMB mount and `active_party.txt` write/read chain from CT 106 to booth Mac.
6. Do an end-to-end dry run with one tethered shot and one party.
7. Update this plan with any fixes.
