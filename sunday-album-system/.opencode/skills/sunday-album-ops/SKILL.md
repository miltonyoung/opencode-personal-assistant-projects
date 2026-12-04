---
name: Sunday Album Operations
description: Diagnostic workflow, setup procedures, and day-of-event operations for the Sunday Album photo booth system.
---

# Sunday Album Operations Skill

## When to load

Load this skill whenever the Sunday Album Support agent needs to:
- Diagnose a problem
- Guide setup or configuration
- Run diagnostic scripts
- Explain day-of-event operations
- Verify component health

## Answer style — read this before replying

The reader is an operator, not an engineer. Everything in this skill is **internal reference**: for you to reason with, not to paste at the user.

- Lead with the one action that fixes or checks the problem.
- Give at most five steps, and name only things the operator can see on screen.
- The commands in *Diagnostic commands reference* are for you to run (they are read-only) or to translate into clicks. Never hand an operator a command list as their to-do.
- Offer technical depth in a single closing line: "Want the technical detail?"

### Saying it in operator language

| Internal | Say instead |
|---|---|
| IPTC keyword `party-<id>` | the photo's party label |
| `CO_CaptureDone` action | the auto-label step in Capture One |
| `watcher-state.json` | the watcher's memory of what it already copied |
| SMB mount `~/sunday_album` | the Mac's connection to the photo drive |
| FastAPI / CT 106 | the iPad's app server |
| PostgreSQL / CT 105 | where the party list is stored |
| Tailnet / Tailscale | the private network that links the booth gear |
| `-43 Invalid process output folder` | Capture One can't save to that folder |
| PID / `pgrep` | whether the watcher is open |

## Diagnostic workflow

For every issue, work through this ordered checklist:

1. **Network / Tailscale**
   - Is the booth Mac online?
   - Can it reach the Synology NAS? (`ping gringotts.tail006229.ts.net`)
   - Can it reach the FastAPI app? (`ping sunday-album-app.tail006229.ts.net`)

2. **SMB mount**
   - Is `~/sunday_album` mounted? (`mount | grep sunday_album`)
   - Is it writable? (`touch ~/sunday_album/test.txt`)
   - Are `booth/` and `parties/` folders visible?

3. **API / backend**
   - Is CT 106 healthy? (`curl http://sunday-album-app.tail006229.ts.net/health?booth_id=booth-1`)
   - Is the database reachable from the API?

4. **Capture One**
   - Are scripts installed in `~/Library/Scripts/Capture One Scripts/`?
   - Is `CO_CaptureDone` firing? (use the auto-tag script)
   - Is the export recipe output folder set to a **local** path (not SMB)?
   - Are keywords being applied? (`party-<id>`)

5. **Watcher app**
   - Is `Sunday Album Photo Watcher.app` running?
   - Is the staging folder set correctly?
   - Are files being copied to `~/sunday_album/parties/<party_id>/`?
   - Check `~/.sunday_album/watcher.log`

6. **iPad / UI**
   - Is the iPad on the Tailnet?
   - Can it open `http://sunday-album-app.tail006229.ts.net`?
   - Is there an active session?
   - Does QR code generation work?

7. **Album / guest links**
   - Does `POST /album/<party_id>/link` return a URL?
   - Does the share URL load?
   - Are photos visible in the shared folder?

## Common failure signatures and fixes

Each signature below is written for you, not for the operator. Translate before replying, and lead with the fix rather than the diagnosis.

### Symptom: Capture One hotkey fails with `-43` Invalid process output folder
**Cause:** Export recipe output folder is on the SMB mount. Capture One's AppleScript `process` command cannot write to SMB-mounted folders.
**Fix:** Set the process recipe output folder to a **local** folder such as `/Users/sundayalbum/Desktop/Sunday Album Staging`. Let the watcher copy files to the NAS.

### Symptom: Watcher is not copying files
**Checks:**
- Is the watcher running? (`pgrep -f "Sunday Album Photo Watcher"`)
- Is staging folder correct in `~/.sunday_album/watcher-config.json`?
- Is `~/sunday_album` mounted and writable?
- Do JPEGs in staging have IPTC keyword `party-<id>`?
- Read `~/.sunday_album/watcher.log`

### Symptom: Active session not reflected in Capture One
**Checks:**
- Does `~/sunday_album/booth/booth-1/active_party.txt` contain the correct party ID?
- Is the iPad showing an active session?
- Did `Next Capture Adjustments` get reset? (In Capture One: Capture → Next Capture Adjustments → uncheck Keywords)

### Symptom: QR code / share link not loading for guests
**Checks:**
- Does the link URL load on a Tailnet device? (`curl -k <url>`)
- Is `PUBLIC_ALBUM_HOST` set in the API env? (Blank until Cloudflare Tunnel is ready)
- Did the API create the party folder before generating the DSM link?

### Symptom: iPad cannot reach the API
**Checks:**
- Is the iPad connected to Tailscale?
- Is `http://sunday-album-app.tail006229.ts.net` reachable from the iPad?
- Is CT 106 running? (`pct exec 106 -- curl -s http://localhost/health`)

## Setup procedures

### New booth Mac setup

1. Install macOS dependencies: Homebrew, `jq`, Tailscale
2. Install Capture One 16.5.11.15
3. Install Python packages for watcher: `watchdog`, `iptcinfo3`, `wxPython`, `py2app`
4. Create `~/.sunday_album/config.json` from `config.example.json`
5. Run `booth/scripts/mount-smb-share.sh` to store SMB credentials and mount `~/sunday_album`
6. Copy AppleScripts to `~/Library/Scripts/Capture One Scripts/`
7. Configure Capture One:
   - Add Auto-Tag script to Capture Done action
   - Set `Next Capture Adjustments` to NOT inherit keywords
   - Create export recipe pointing to local staging folder
8. Build and install `Sunday Album Photo Watcher.app`
9. Add mount helper and watcher app to Login Items
10. Test tether, export, watcher, API, and share link end-to-end

See `docs/setup-guide.md` for the full procedure.

## Approval gates

Before any of these actions, get explicit user approval:

- Editing `~/.sunday_album/config.json`
- Editing `~/.sunday_album/watcher-config.json`
- Remounting `~/sunday_album`
- Restarting Capture One
- Restarting the watcher app
- Changing Capture One process recipes or export settings
- Running `docker compose` commands on CT 106
- Running database migrations on CT 105
- Changing the API env file

## Diagnostic commands reference

For you to run. Do not paste these at an operator.

```bash
# Check SMB mount
mount | grep sunday_album
ls -la ~/sunday_album/
touch ~/sunday_album/test_write_$(date +%s).txt && echo OK || echo FAIL

# Check watcher
pgrep -f "Sunday Album Photo Watcher" && echo "running" || echo "not running"
cat ~/.sunday_album/watcher-config.json
cat ~/.sunday_album/watcher.log | tail -20

# Check Capture One scripts
ls -la ~/Library/Scripts/Capture\ One\ Scripts/
cat ~/.sunday_album/config.json

# Check API
curl -s "http://sunday-album-app.tail006229.ts.net/health?booth_id=booth-1" | python3 -m json.tool

# Check active party
cat ~/sunday_album/booth/booth-1/active_party.txt

# Check party photos
ls -la ~/sunday_album/parties/
```

For the full reference, see `docs/operations-manual.md`.
