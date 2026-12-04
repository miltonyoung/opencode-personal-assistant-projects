# Capture One Tethered Auto-Export / Hotkey Plan

## Goal

While tethering in Capture One on macOS, tag each new shot with the active Sunday
Album party, then automatically (and manually) export photos that have not yet
been exported, mark them with the keyword `exported`, and use whatever
Process/Export Recipes are currently enabled.

## Booth configuration

Each booth Mac reads its identity from a local JSON file:

```
~/.sunday_album/config.json
```

Example for booth 1:

```json
{
  "booth_id": "booth-1",
  "active_party_share_root": "/Users/sundayalbum/sunday_album/booth"
}
```

The AppleScript shells out to `jq` to parse the JSON and extract
`booth_id` and `active_party_share_root`, then reads:

```
/Users/sundayalbum/sunday_album/booth/<booth_id>/active_party.txt
```

If the file is missing or empty, the fallback keyword is `party-unassigned`.

A template is in `config.example.json`.

## SMB share setup on the booth Mac

The booth Mac must mount the Sunday Album SMB share at `/Volumes/sunday_album`
so the AppleScript can read `active_party.txt`.

### Details

- NAS: `gringotts.tail006229.ts.net`
- Share name: `sunday_album`
- Mount point: `/Volumes/sunday_album`
- Path per booth: `/Volumes/sunday_album/booth/<booth_id>/active_party.txt`

### Automated setup

Run `booth/scripts/mount-smb-share.sh` on the booth Mac:

```bash
./booth/scripts/mount-smb-share.sh
```

It will:

1. Ask for the SMB username and password for the Synology.
2. Store them in the macOS Keychain.
3. Write `~/.sunday_album/mount-sunday-album.sh`.
4. Mount `/Volumes/sunday_album` now.
5. Add the mount helper as a Login Item so it mounts automatically after reboot.

### Manual setup (if preferred)

1. In Finder, choose **Go → Connect to Server** and enter:
   ```
   smb://gringotts.tail006229.ts.net/sunday_album
   ```
2. Enter credentials and choose to save them in Keychain.
3. Open **System Settings → General → Login Items**.
4. Click the plus and add the mounted `sunday_album` share so it reconnects at login.

### Verify

```bash
ls /Volumes/sunday_album/booth/booth-1/
```

You should see `active_party.txt` when a session is active.

## Platform

- macOS
- Capture One 16.5.11.15 (AppleScript support confirmed)

## Constraints

- On Capture One 16.5.x the `CO_BatchDone` background handler (which returns
  exported file paths) is **not** available. It was added in 16.7.3.
- Therefore the keyword `exported` must be applied **before** the export is
  triggered, and the enabled recipe(s) must be configured to include keywords
  in exported metadata.
- AppleScript is the only supported scripting API on macOS. There is no
  equivalent on Windows.

## Two modes

### 1. Auto-export on capture (with 2-minute editing window)

When a new tethered image lands in Capture One, a background AppleScript handler
fires. The script waits 2 minutes, then checks whether the variant already has
the keyword `exported`. If it does not, the keyword is added and the image is
processed using the currently enabled recipes.

The 2-minute delay is implemented as a simple `delay 120` inside the
`CO_CaptureDone` handler. This means the handler is blocked for 2 minutes; if
you shoot faster than every 2 minutes, the delays stack. A future improvement is
an `on idle` queue that checks timestamps and exports anything older than 2
minutes.

### 2. Manual hotkey for all unexported photos

A foreground AppleScript scans all variants in the current collection, skips any
already tagged `exported`, adds the keyword, and triggers `process` for each.
This is bound to a keyboard shortcut via the Capture One Scripts menu and macOS
App Shortcuts.

## Files

Installed on each booth Mac:

```
~/.sunday_album/config.json                # booth identity + SMB share path
~/Library/Scripts/Capture One Scripts/
├── Export Unexported.scpt                 # foreground export hotkey
└── Background Scripts/
    └── Auto Tag Party.scpt                # background capture handler
```

Source files tracked in this repo:

```
sunday-album-system/
├── booth/capture-one/auto-tag-party.applescript
├── booth/capture-one/export-unexported.applescript
├── booth/watcher/sundayalbum-watcher.py               # file watcher/router for booth Mac
├── booth/watcher/setup.py                             # py2app build script for the watcher
├── config.example.json
└── booth/scripts/mount-smb-share.sh
```

The watcher is built into a native macOS `.app` bundle (`Sunday Album Photo
Watcher.app`) using `py2app`. Install the `.app` in `/Applications` on each
booth Mac.

## Draft script — Auto Tag Party (`booth/capture-one/auto-tag-party.applescript`)

```applescript
(*
  Background handler: on every tethered capture, read the active party from the
  SMB share and tag the variant with party-<id>. Falls back to party-unassigned.
*)

use AppleScript version "2.4"
use scripting additions

property configPath : (POSIX path of (path to home folder as string)) & ".sunday_album/config.json"
property fallbackParty : "unassigned"

on CO_CaptureDone(rawFilePath)
	set {boothID, partyFile} to loadBoothConfig()
	set partyID to readActiveParty(partyFile)
	
	tell application "Capture One"
		tell front document
			-- Capture One fires CO_CaptureDone immediately after a tethered capture.
			-- The new variant is the last one in the document's variants list, so tag
			-- only that one and never the whole selection.
			set allVariants to variants
			set variantCount to count of allVariants
			if variantCount is 0 then
				display notification "No variants found to tag." with title "Sunday Album Party Tag"
				return
			end if
			set targetVariants to {item variantCount of allVariants}
			
			if (count of targetVariants) is 0 then
				display notification "Could not find a variant to tag for " & rawFilePath with title "Sunday Album Party Tag"
				return
			end if
			
			repeat with v in targetVariants
				tell v to make keyword with properties {name:"party-" & partyID}
			end repeat
			display notification "Tagged " & (count of targetVariants) & " variant(s) with party-" & partyID with title "Sunday Album Party Tag"
		end tell
	end tell
end CO_CaptureDone

on loadBoothConfig()
	try
		set boothID to do shell script "jq -r '.booth_id' " & quoted form of configPath
	on error
		set boothID to "booth-1"
	end try
	try
		set shareRoot to do shell script "jq -r '.active_party_share_root' " & quoted form of configPath
	on error
		set shareRoot to "/Users/sundayalbum/sunday_album/booth"
	end try
	return {boothID, shareRoot & "/" & boothID & "/active_party.txt"}
end loadBoothConfig

on readActiveParty(partyFile)
	try
		set fileText to do shell script "cat " & quoted form of partyFile & " 2>/dev/null || true"
		set cleanText to do shell script "echo " & quoted form of fileText & " | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' | grep -v '^$' | head -n 1"
		if cleanText is "" then
			return fallbackParty
		end if
		return cleanText
	on error
		return fallbackParty
	end try
end readActiveParty
```

## Draft script — Export Unexported (`booth/capture-one/export-unexported.applescript`)

```applescript
(*
  Export all variants in the current collection that are not tagged "exported".
  Uses the recipes currently enabled in Capture One.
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
			display notification "No unexported photos found." with title "Sunday Album Export"
			return
		end if
		
		repeat with v in unexportedVariants
			tell v to make keyword with properties {name:"exported"}
			-- Process the variant object directly instead of converting to a path.
			set batchID to process v
			if batchID starts with "ERROR" then
				display notification batchID with title "Sunday Album Export Error"
			end if
		end repeat
		
		display notification "Queued " & exportCount & " photo(s) for export." with title "Sunday Album Export"
	end tell
end tell
```

## Installation steps

1. Run `booth/scripts/mount-smb-share.sh` to mount the Sunday Album SMB share on the
   booth Mac so the AppleScript can read `active_party.txt`. The share will appear
   at `/Users/sundayalbum/sunday_album`.
2. Create the booth config file:
   ```bash
   mkdir -p ~/.sunday_album
   # Copy the example and edit booth_id for this Mac
   cp config.example.json ~/.sunday_album/config.json
   ```
3. Ensure Capture One shows the Scripts menu:
   - **Capture One → Preferences → Plugins / Scripts → Show Scripts menu**
4. Create scripts folder if it does not exist:
   ```bash
   mkdir -p "~/Library/Scripts/Capture One Scripts/Background Scripts"
   ```
5. Copy `Sunday Album Auto Tag Party.scpt` into `Background Scripts/`.
6. Copy `Export Unexported.scpt` into `Capture One Scripts/`.
7. Restart Capture One so background scripts are loaded.
8. Configure **Next Capture Adjustments** so new captures don't inherit old keywords:
   - Open the **Capture** tool tab (left panel)
   - Find **Next Capture Adjustments**
   - Set it to **Copy specific from last...**
   - Include everything **except** Keywords

   If you skip this, every new tethered shot will copy all keywords from the
   previous/selected variant, causing multiple `party-*` and `exported` tags to
   appear on every photo.
9. For the export hotkey:
   - **System Settings → Keyboard → Keyboard Shortcuts → App Shortcuts**
   - Add a shortcut for **Capture One** with menu title exactly `Export Unexported`.
   - If the shortcut does not appear in System Settings, add a dummy shortcut
     first, quit Capture One and System Settings, run the script once from the
     Scripts menu, then remove the dummy and add the real shortcut.

## Recipe metadata requirement

For the `exported` keyword to travel with the exported file, each enabled
Process/Export Recipe must be set to include keywords:

- Select the recipe
- In the **Metadata** tab, set **Keywords** to **Default** or **All keywords**
- Do **not** use **No keywords**

## Open questions before finalizing

1. Should the manual hotkey operate on the current selection or all variants in
   the current collection? (Plan assumes all in current collection.)
2. Should the keyword `exported` also be written to a Capture One keyword
   library, or is a plain keyword sufficient?
3. Is the 2-minute `delay` acceptable, or should we build the `on idle` queue
   version immediately to avoid stacking delays during rapid shooting?
4. Where should exported files go? The current enabled recipes control this; the
   script does not set output location.
5. Should we combine party tagging and auto-export into one background script,
   or keep them separate (tag on capture, export via hotkey)?

## Next actions

1. Finalize answers to the open questions above.
2. Set up SMB auto-mount on the booth Mac.
3. Create `~/.sunday_album/config.json` on the booth Mac.
4. Compile and install both `.scpt` files on the Mac.
5. Configure **Next Capture Adjustments** so new captures don't inherit old keywords.
6. Test a tethered shot: verify only the latest variant gets exactly one `party-<id>` keyword.
7. Test manual export hotkey and verify `exported` keyword + output.
8. Build and install the file watcher app:
   - Install dependencies: `pip3 install --user watchdog iptcinfo3 Pillow wxPython py2app`
   - Build: `python3 booth/watcher/setup.py py2app`
   - Move `dist/Sunday Album Photo Watcher.app` to `/Applications`
   - Launch from Launchpad or `/Applications`
   - Select the **staging folder** where Capture One exports JPEGs
   - The destination is fixed to `/Users/sundayalbum/sunday_album/parties`
   - Click **Start Watcher**
   - Add to Login Items if it should start automatically when the booth Mac boots
9. Test the file watcher end-to-end: export a photo and verify it lands in
   `/Users/sundayalbum/sunday_album/parties/<party_id>/<filename>`.
10. Apply database migration `db/migrations/005_album_url.sql` on CT 105.
11. Configure Cloudflare Tunnel for `download.sundayalbum.co` pointing to the
    Synology and add DSM credentials to `infrastructure/env/sunday-album-app.env`.
12. Redeploy the API to CT 106.
13. Test `POST /album/<party_id>/link` and verify the QR code on the iPad.
14. Update this plan with any script fixes and commit the final scripts.

## References

- Emory Dunn CaptureOneScripts: `CO_CaptureDone` and `process` examples
  (https://github.com/emorydunn/CaptureOneScripts)
- Capture One AppleScript workflow guide
  (https://support.captureone.com/hc/en-us/articles/360002681418)
- Capture One 16.7.3 release notes: `CO_BatchDone` added later
  (https://support.captureone.com/hc/en-us/articles/33550967023389)
