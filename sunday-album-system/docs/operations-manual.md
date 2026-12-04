# Sunday Album Operations Manual

This manual is the authoritative reference for the Sunday Album photo booth system. It is intended for the Sunday Album Support agent and on-site operators.

**System version:** current as of 2026-12-04  
**Latest checkpoint:** `vault/projects/sunday-album-system/checkpoint-2026-12-04.md` in the Jarvis project  
**Latest code commit:** see `git log` in this repo for current HEAD

## Table of contents

1. [System overview](#system-overview)
2. [Architecture](#architecture)
3. [Components and responsibilities](#components-and-responsibilities)
4. [Network and hostnames](#network-and-hostnames)
5. [Configuration files](#configuration-files)
6. [Data flow](#data-flow)
7. [Day-of-event procedure](#day-of-event-procedure)
8. [Troubleshooting](#troubleshooting)
9. [Diagnostic scripts](#diagnostic-scripts)
10. [Recovery procedures](#recovery-procedures)
11. [Security notes](#security-notes)

---

## 1. System overview

Sunday Album is a tethered photo booth system for events. It lets a photographer shoot with Capture One, automatically route photos to party-specific folders on a Synology NAS, and share those folders with guests via QR codes.

### High-level flow

1. **Check in** — Operator creates a party on the iPad UI and starts a session.
2. **Tag** — Capture One auto-tags each new tethered photo with `party-<id>`.
3. **Export** — Operator presses `⌘⇧E` to export JPEGs to a local staging folder.
4. **Route** — Watcher app copies JPEGs from staging to `~/sunday_album/parties/<party_id>/` on the NAS.
5. **Share** — iPad generates/returns a DSM File Station share link as a QR code.
6. **Download** — Guests scan the QR code and download full-resolution photos directly from the NAS.

The FastAPI backend stays on the Tailscale network only. Public access is provided through the Synology share link (and later, a Cloudflare Tunnel).

---

## 2. Architecture

```
Guest (public internet)
    |
    | HTTPS share link
    v
Synology NAS (DSM File Station)
    ^
    | SMB / writes parties/ folder
Booth Mac
    | Capture One export to local staging
    | Watcher copies to SMB share
    v
SMB share mounted at ~/sunday_album
    |
    | active_party.txt
    v
FastAPI app on CT 106 (Tailnet)
    |
    | PostgreSQL
    v
CT 105 (Tailnet)

iPad (Tailnet) talks to FastAPI app
```

---

## 3. Components and responsibilities

### 3.1 iPad web UI

- URL: `http://sunday-album-app.tail006229.ts.net`
- Used by booth operator to create parties, start/end sessions, view QR codes
- No active session: shows party list, walk-up button, QR button per party
- Active session: shows big End Session button and QR code for active party's album

### 3.2 FastAPI backend (CT 106)

- Container: `sunday-album-api`
- Tailnet hostname: `sunday-album-app.tail006229.ts.net`
- Port: 80 → container 8000
- Responsibilities:
  - Party CRUD
  - Session start/end
  - Write `active_party.txt` per booth
  - Generate DSM File Station share links (`POST /album/{party_id}/link`)
  - Internal album gallery fallback (`GET /album/{party_id}`)

### 3.3 PostgreSQL database (CT 105)

- Container/VM: `sunday-album-db`
- Tailnet hostname: `sundayalbum-db.tail006229.ts.net`
- Database: `sunday_album`
- Key tables:
  - `booth` — booth identifiers
  - `party` — party records; includes `album_url` and `album_expires_at`
  - `session` — active and ended sessions

### 3.4 Synology NAS

- Tailnet hostname: `gringotts.tail006229.ts.net`
- SMB share: `sunday_album`
- Folder structure:
  - `/sunday_album/booth/<booth_id>/active_party.txt`
  - `/sunday_album/parties/<party_id>/<photos>`
- DSM user for API: `sundayalbum`
- File Station share links are 30 days, no password

### 3.5 Booth Mac

- Host: `sundayalbum@192.168.0.221`
- User: `sundayalbum`
- macOS with Capture One 16.5.11.15
- SMB mount at `~/sunday_album`
- Capture One scripts in `~/Library/Scripts/Capture One Scripts/`
- Watcher app: `~/Desktop/Sunday Album Photo Watcher.app`

### 3.6 Watcher app

- Built from `booth/watcher/sundayalbum-watcher.py` using `booth/watcher/setup.py` + py2app
- Watches a local staging folder for new JPEGs
- Reads IPTC keyword `party-<id>`
- Copies files (not moves) to `~/sunday_album/parties/<party_id>/`
- Tracks copied files in `~/.sunday_album/watcher-state.json` to avoid duplicates

### 3.7 Capture One scripts

- `Auto-Tag Party.scpt` (from `booth/capture-one/auto-tag-party.applescript`)
  - Hooked to `CO_CaptureDone`
  - Tags latest variant with `party-<id>`
- `Export Unexported.scpt` (from `booth/capture-one/export-unexported.applescript`)
  - Bound to hotkey `⌘⇧E`
  - Exports variants that don't have `exported` keyword
  - Adds `exported` keyword after export

---

## 4. Network and hostnames

| Resource | Hostname / IP | Purpose |
|---|---|---|
| Proxmox host | `192.168.0.244` | Hosts CT 105 and CT 106 |
| Database VM | `sundayalbum-db.tail006229.ts.net` | PostgreSQL |
| API container host | `sunday-album-app.tail006229.ts.net` | FastAPI app |
| Synology NAS | `gringotts.tail006229.ts.net` | SMB + DSM |
| Booth Mac | `sundayalbum@192.168.0.221` | Capture One + watcher |

All non-public traffic is over Tailscale.

---

## 5. Configuration files

### 5.1 Booth Mac: `~/.sunday_album/config.json`

```json
{
  "booth_id": "booth-1",
  "active_party_share_root": "/Users/sundayalbum/sunday_album/booth"
}
```

- `booth_id` must match the booth configured in the API/database.
- `active_party_share_root` must point to the mounted SMB share's `booth` folder.

Template: `config.example.json` in repo.

### 5.2 Booth Mac: `~/.sunday_album/watcher-config.json`

```json
{
  "staging": "/Users/sundayalbum/Desktop/Sunday Album Staging"
}
```

- Only the staging folder is configurable; destination is hardcoded to `~/sunday_album/parties`.

### 5.3 CT 106: `/opt/sunday-album-api/.env`

```
DATABASE_URL=postgresql+psycopg2://sunday_album_app:<password>@sundayalbum-db.tail006229.ts.net:5432/sunday_album
BOOTH_ID=booth-1
EVENT_SLUG=2026-12-15-skateland
ACTIVE_PARTY_SHARE_ROOT=/Volumes/sunday_album/booth
ALBUM_PHOTO_ROOT=/Volumes/sunday_album/parties
DSM_BASE_URL=https://gringotts.tail006229.ts.net:5001
DSM_USER=sundayalbum
DSM_PASSWORD=<password>
DSM_VERIFY_SSL=false
DSM_ALBUM_ROOT=/sunday_album/parties
PUBLIC_ALBUM_HOST=
SHARE_LINK_EXPIRE_DAYS=30
```

### 5.4 CT 106: docker-compose.yml mount points

- `ACTIVE_PARTY_SHARE_ROOT` mounted read-write
- `ALBUM_PHOTO_ROOT` mounted read-write (so the API can create party folders)

### 5.5 Booth Mac: SMB mount helper

- Path: `~/.sunday_album/mount-sunday-album.sh`
- Mounts `//sundayalbum@gringotts.tail006229.ts.net/sunday_album` to `~/sunday_album`
- Credentials stored in macOS Keychain under service `Sunday Album SMB`

---

## 6. Data flow

### During a session

1. Operator taps **Start Session** on iPad for party `smith-family-abc123`.
2. API writes `active_party.txt` with content `smith-family-abc123` to `~/sunday_album/booth/booth-1/`.
3. API creates the party folder `~/sunday_album/parties/smith-family-abc123/`.
4. API calls DSM to create a File Station share link for that folder.
5. API stores `album_url` on the party record and returns it to the iPad.
6. iPad displays the URL as a QR code.

### During tethered shooting

1. Photographer tethers a shot.
2. `CO_CaptureDone` fires the auto-tag script.
3. Script reads `active_party.txt` and tags the newest variant with `party-smith-family-abc123`.

### During export

1. Operator selects variants and presses `⌘⇧E`.
2. Capture One exports JPEGs to the local staging folder.
3. Script adds `exported` keyword to those variants.

### After export

1. Watcher detects new JPEG in staging folder.
2. Watcher reads IPTC keywords, finds `party-smith-family-abc123`.
3. Watcher copies the file to `~/sunday_album/parties/smith-family-abc123/`.
4. Guest scans QR code and downloads the photo from the NAS.

### Ending a session

1. Operator taps **End Session** on iPad.
2. API clears `active_party.txt` (writes `unassigned`).
3. API ends the session in the database.

---

## 7. Day-of-event procedure

### Pre-event checklist

- [ ] Tailscale is running on booth Mac, Synology, CT 105, CT 106, and iPad.
- [ ] SMB share is mounted at `~/sunday_album`.
- [ ] Capture One is open with the correct catalog/session.
- [ ] Capture One scripts are installed.
- [ ] Auto-Tag script is bound to `CO_CaptureDone`.
- [ ] Export recipe output folder is a **local** path.
- [ ] Watcher app is running with correct staging folder.
- [ ] iPad can reach `http://sunday-album-app.tail006229.ts.net`.
- [ ] Test party created and share link loads.

### During the event

1. Create or select a party on the iPad.
2. Start the session.
3. Confirm active party on iPad matches the QR code / `active_party.txt`.
4. Shoot tethered; verify auto-tag notification appears.
5. Export photos using `⌘⇧E`.
6. Watch watcher log for copy confirmations.
7. Tell guests to scan the QR code.
8. End session when the party is done.

### End of event

1. End any active session.
2. Confirm all photos copied to `~/sunday_album/parties/`.
3. Share final album links with hosts if needed.
4. Rotate database password if it was previously exposed (post-event security task).

---

## 8. Troubleshooting

### 8.1 Capture One auto-tag not working

**Symptom:** New tethered captures are not tagged with `party-<id>`.

**Diagnostic steps:**
1. Check `~/.sunday_album/config.json` exists and has correct `booth_id` and `active_party_share_root`.
2. Check `~/sunday_album/booth/booth-1/active_party.txt` exists and contains a party ID.
3. Check `~/Library/Scripts/Capture One Scripts/` contains the auto-tag script.
4. In Capture One, verify `CO_CaptureDone` action is set to the script.
5. Check that `Next Capture Adjustments` does **not** include Keywords.
6. Look for Capture One notifications.

**Fixes:**
- If `active_party.txt` is missing or says `unassigned`, start a session on the iPad.
- If the script is not installed, copy it from the repo and restart Capture One.
- If `Next Capture Adjustments` includes Keywords, disable it.

### 8.2 Export hotkey fails with `-43` Invalid process output folder

**Symptom:** `Export Unexported.scpt` fails.

**Cause:** Export recipe output folder is on the SMB mount.

**Fix:**
1. In Capture One, open the active process recipe.
2. Set Output Folder to a **local** path such as `/Users/sundayalbum/Desktop/Sunday Album Staging`.
3. Re-run the export.

### 8.3 Watcher not copying files

**Symptom:** JPEGs sit in staging but don't appear in `~/sunday_album/parties/<party_id>/`.

**Diagnostic steps:**
1. Is watcher running? `pgrep -f "Sunday Album Photo Watcher"`
2. Check staging folder in `~/.sunday_album/watcher-config.json`.
3. Check `~/.sunday_album/watcher.log` for errors.
4. Check that staging JPEGs have IPTC keyword `party-<id>`.
5. Check `~/sunday_album` is mounted and writable.

**Fixes:**
- Start watcher app.
- Update staging folder in watcher config.
- Remount SMB share.
- If keyword is missing, fix auto-tag script or Next Capture Adjustments.

### 8.4 iPad can't reach API

**Symptom:** iPad shows offline or blank page.

**Diagnostic steps:**
1. Is iPad connected to Tailscale?
2. Can the iPad open `http://sunday-album-app.tail006229.ts.net/health?booth_id=booth-1`?
3. Is CT 106 running? Check from Proxmox: `pct exec 106 -- curl -s http://localhost/health`

**Fixes:**
- Connect iPad to Tailscale.
- If CT 106 is down, redeploy using `infrastructure/deploy/deploy-sunday-album-app.sh`.

### 8.5 Share link doesn't work for guests

**Symptom:** QR code scans but link doesn't load on public internet.

**Cause:** Cloudflare Tunnel not set up yet.

**Fix:** Set up Cloudflare Tunnel for `download.sundayalbum.co` pointing to Synology, then set `PUBLIC_ALBUM_HOST=https://download.sundayalbum.co` in the API env file and redeploy.

If the link doesn't work even on Tailnet:
1. Check `party.album_url` in database.
2. Verify the share token is still valid in DSM.
3. Check `~/.sunday_album/parties/<party_id>/` contains photos.

### 8.6 Database connection errors

**Symptom:** API health check shows database disconnected.

**Diagnostic steps:**
1. Can CT 106 reach `sundayalbum-db.tail006229.ts.net:5432`? `telnet` or `nc` test.
2. Is CT 105 running? `pct status 105` on Proxmox.
3. Is PostgreSQL service running? `pct exec 105 -- pg_isready`.

**Fixes:**
- Start CT 105.
- Start PostgreSQL: `pct exec 105 -- systemctl start postgresql`.
- Verify database password in env file matches CT 105.

---

## 9. Diagnostic scripts

Operator-facing steps live in `docs/operator-quick-reference.md`. The sections below are the internal reference the support agent translates from — do not paste them at an operator.

### 9.1 `booth/scripts/diagnose.sh`

Run this on the booth Mac to check local health. The first and last thing it prints is a plain-language verdict with one next action (`--verdict-only` prints just that).

Checks:
- Network connectivity to Tailscale hosts
- SMB mount status and writability
- Capture One script presence
- Watcher process and configuration
- Staging folder existence
- Recent watcher log entries
- Active party file content
- Party folders on NAS

### 9.2 Remote checks from Jarvis / support agent

From the support session, you can also run:

```bash
# Booth Mac SMB and watcher
ssh sundayalbum@192.168.0.221 bash /path/to/diagnose.sh

# API health via Proxmox
ssh root@192.168.0.244 pct exec 106 -- curl -s http://localhost/health

# Database health
ssh root@192.168.0.244 pct exec 105 -- pg_isready
```

---

## 10. Recovery procedures

### 10.1 Remount SMB share on booth Mac

```bash
~/.sunday_album/mount-sunday-album.sh
```

If that fails because the password is not in Keychain, re-run the setup:

```bash
booth/scripts/mount-smb-share.sh
```

### 10.2 Restart watcher app

1. Quit `Sunday Album Photo Watcher.app`.
2. Relaunch it from Desktop or `/Applications`.
3. Verify staging folder and click Start Watcher.

### 10.3 Restart API container

On Proxmox host:

```bash
pct exec 106 -- bash -c "cd /opt/sunday-album-api && docker compose restart"
```

Or redeploy fully:

```bash
cd /tmp/sundayalbum-app-infra
./infrastructure/deploy/deploy-sunday-album-app.sh
```

### 10.4 Reset active party manually

If a session is stuck:

```bash
echo "unassigned" > ~/sunday_album/booth/booth-1/active_party.txt
```

Then end the session properly from the iPad UI.

---

## 11. Security notes

- The database password was previously committed to git in `sunday-album-app.env`. It should be rotated after the first event.
- DSM `sundayalbum` user should have minimal permissions: File Station and access to `/sunday_album` only.
- Share links are public and unprotected. Anyone with the link can download the photos.
- Cloudflare Tunnel will expose only the Synology, not the FastAPI app.
- Do not commit real `.env` files to git. Use the `.env.example` templates.
