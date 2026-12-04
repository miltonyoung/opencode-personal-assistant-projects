# Sunday Album Check-in API

FastAPI service that runs in CT 106 (`sunday-album-app`) and is used from the booth iPad. It manages parties and sessions, stores data in the shared PostgreSQL database, writes per-booth `active_party.txt` files to the Synology SMB share for Capture One on each booth Mac, and serves public photo albums for guests.

## Responsibilities

- Create parties with contact info.
- List parties for the current event and booth.
- Start and end booth sessions.
- Write `/Volumes/sunday_album/booth/<booth_id>/active_party.txt`.
- Prevent multiple active sessions on the same booth at once.

## Run locally

```bash
cd api
uv sync
# Load DATABASE_URL, DB_PASSWORD, BOOTH_ID, EVENT_SLUG, ACTIVE_PARTY_SHARE_ROOT
source ../db/.env
uv run uvicorn sunday_album_api.main:app --host 0.0.0.0 --port 8000
```

## API endpoints

All endpoints below accept a `booth_id` query parameter or `X-Booth-ID` header. If omitted, the `BOOTH_ID` environment variable is used.

| Method | Path | Description |
|---|---|---|
| `GET` | `/health?booth_id=...` | Database connectivity + per-booth active_party file status |
| `GET` | `/booths` | List all configured booths |
| `POST` | `/booths` | Create a new booth explicitly |
| `GET` | `/parties?booth_id=...` | List parties for the current event and booth |
| `POST` | `/parties?booth_id=...` | Create a new party; the API auto-generates a slug ID from `party_name` |
| `GET` | `/parties/{party_id}?booth_id=...` | Get party details |
| `PUT` | `/parties/{party_id}?booth_id=...` | Update party contact/name details |
| `DELETE` | `/parties/{party_id}?booth_id=...` | Delete party if it has no sessions; use `?force=true` to also delete its sessions |
| `POST` | `/parties/walk-up?booth_id=...` | Quick-create and immediately start a walk-up party |
| `POST` | `/sessions/start?party_id=...&booth_id=...` | Start a session for a party |
| `POST` | `/sessions/{session_id}/end?booth_id=...` | End an active session; use `active` as session_id to end the currently active session |
| `GET` | `/sessions/active?booth_id=...` | Get the currently active session |
| `GET` | `/album/{party_id}` | Internal photo album page for a party (no authentication) |
| `GET` | `/album/{party_id}/raw/{filename}` | Serve a single photo (JPEG) |
| `GET` | `/album/{party_id}/download/{filename}` | Download a single photo as an attachment |
| `POST` | `/album/{party_id}/link` | Create a public DSM File Station share link for the party folder and store it on the party record |

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | yes | PostgreSQL connection string (e.g. `postgresql://sunday_album_app:<password>@sundayalbum-db.tail006229.ts.net:5432/sunday_album`) |
| `EVENT_SLUG` | yes | Current event folder name |
| `ACTIVE_PARTY_SHARE_ROOT` | yes | Directory where per-booth `active_party.txt` files are written (e.g. `/Volumes/sunday_album/booth`) |
| `ALBUM_PHOTO_ROOT` | yes | Directory where party photo folders are served from (e.g. `/Volumes/sunday_album/parties`) |
| `DSM_BASE_URL` | yes* | URL to reach the Synology DSM API (e.g. `https://gringotts.tail006229.ts.net:5001`) |
| `DSM_USER` | yes* | DSM username for creating share links |
| `DSM_PASSWORD` | yes* | DSM password for that user |
| `DSM_VERIFY_SSL` | no | Whether to verify DSM SSL certificate. Set to `false` when using Tailscale MagicDNS with a self-signed DSM cert (default `false`). |
| `DSM_ALBUM_ROOT` | no | File Station path to party folders (default `/sunday_album/parties`) |
| `PUBLIC_ALBUM_HOST` | no | Public host to rewrite share links to (e.g. `https://download.sundayalbum.co`). If omitted, the raw DSM share URL is returned. |
| `SHARE_LINK_EXPIRE_DAYS` | no | Expiration for DSM share links (default `30`) |

*Required only if using `POST /album/{party_id}/link`.|

## Future features

- Operator login / shift tracking
- Email-sending integration
- Multi-booth dashboard
