# Sunday Album Infrastructure

Provisioning scripts and reference files for the Sunday Album technical stack.

## Files

| File | Purpose |
|---|---|
| `provision-sundayalbum-db.sh` | Proxmox CT provisioning script for `sundayalbum-db` (CT 105) |
| `provision-sunday-album-app.sh` | Proxmox CT provisioning script for `sunday-album-app` (CT 106) |
| `deploy-sunday-album-app.sh` | Deploy the FastAPI app to CT 106 |
| `init-db.sql` | Initial PostgreSQL schema (run once; future changes via Alembic) |
| `provision.env` | Generated database password for CT 105. **Not committed.** |
| `sunday-album-app.env` | API environment variables for CT 106. **Not committed.** |
| `migrate-002-auto-party-id.sql` | Migration: auto-generate party IDs and enforce email NOT NULL |
| `migrate-003-walkup-flag.sql` | Migration: add is_walkup flag to party table |
| `migrate-004-booth-table.sql` | Migration: add explicit booth table and foreign keys |

## Provisioning `sundayalbum-db` (CT 105)

> ⚠️ One-time use on Proxmox: copy this folder to the host, run the scripts, then delete it from the host to avoid leaving secrets behind. The canonical copy remains in the projects repo.

1. Copy this folder to the Proxmox host (do not mount the projects repo persistently):
   ```bash
   rsync -av /path/to/sunday-album-system/infrastructure/ root@proxmox:/tmp/sundayalbum-db-infra/
   ```
2. Ensure `provision.env` exists with `DB_PASSWORD=<secret>`.
3. Run as root:
   ```bash
   cd /tmp/sundayalbum-db-infra
   chmod +x provision-sundayalbum-db.sh
   ./provision-sundayalbum-db.sh
   ```
4. Authenticate Tailscale when the script prints the auth URL:
   ```bash
   pct exec 105 -- tailscale up
   ```
5. Run the initial schema:
   ```bash
   pct exec 105 -- sudo -u postgres psql sunday_album -f /tmp/sundayalbum-db-infra/init-db.sql
   ```
6. (If re-provisioning an existing CT) Apply any pending migration files:
   ```bash
   pct exec 105 -- sudo -u postgres psql sunday_album -f /tmp/sundayalbum-db-infra/migrate-002-auto-party-id.sql
   ```
7. Verify the Tailscale MagicDNS hostname resolves:
   ```bash
   pct exec 105 -- sudo -u postgres psql sunday_album -f /tmp/sundayalbum-db-infra/migrate-002-auto-party-id.sql
   ```
8. Verify the Tailscale MagicDNS hostname resolves:
   ```bash
   ping sundayalbum-db.tail006229.ts.net
   ```
9. Delete the temporary folder:
   ```bash
   rm -rf /tmp/sundayalbum-db-infra
   ```

## Applying future database migrations

If the schema changes after initial provisioning, copy the migration file to the Proxmox host and run it against CT 105:

```bash
pct exec 105 -- sudo -u postgres psql sunday_album -f /path/to/migrate-NNN-description.sql
```

## Provisioning `sunday-album-app` (CT 106)

1. Ensure CT 105 is healthy and on Tailscale.
2. Create the SMB credentials file on the Proxmox host:
   ```bash
   install -m 600 /dev/null /root/.smbcredentials-sunday-album
   cat > /root/.smbcredentials-sunday-album <<EOF
   username=<synology_user>
   password=<synology_password>
   EOF
   chmod 600 /root/.smbcredentials-sunday-album
   ```
3. Ensure `sunday-album-app.env` exists with the correct `DATABASE_URL`, `BOOTH_ID`, `EVENT_SLUG`, `ACTIVE_PARTY_SHARE_ROOT`, and `ALBUM_PHOTO_ROOT`.
   Example:
   ```
   DATABASE_URL=postgresql+psycopg2://sunday_album_app:<password>@sundayalbum-db.tail006229.ts.net:5432/sunday_album
   BOOTH_ID=booth-1
   EVENT_SLUG=skateland-chandler
   ACTIVE_PARTY_SHARE_ROOT=/Volumes/sunday_album/booth
   ALBUM_PHOTO_ROOT=/Volumes/sunday_album/parties
   ```
4. Copy this folder to the Proxmox host:
   ```bash
   rsync -av /path/to/sunday-album-system/infrastructure/ root@proxmox:/tmp/sundayalbum-app-infra/
   ```
5. Run as root:
   ```bash
   cd /tmp/sundayalbum-app-infra
   chmod +x provision-sunday-album-app.sh
   ./provision-sunday-album-app.sh
   ```
6. Authenticate Tailscale on CT 106:
   ```bash
   pct exec 106 -- tailscale up
   ```
7. Copy the API source to the Proxmox host:
   ```bash
   rsync -av --exclude='.venv' /path/to/sunday-album-system/api/ root@proxmox:/home/automation/sunday-album-api/
   ```
8. Deploy the API:
   ```bash
   chmod +x deploy-sunday-album-app.sh
   ./deploy-sunday-album-app.sh
   ```
9. Verify the API:
   ```bash
   curl http://sunday-album-app.tail006229.ts.net/health
   ```
10. Delete the temporary folder:
   ```bash
   rm -rf /tmp/sundayalbum-app-infra
   ```

## Booth Mac SMB setup

After the server infrastructure is provisioned, each booth Mac must mount the
Sunday Album SMB share so Capture One can read `active_party.txt`.

See `../macos-mount-sunday-album.sh` and `../capture-one-auto-export-plan.md` for
the booth-side setup steps.

## Guest album access

Photos copied to `ALBUM_PHOTO_ROOT/<party_id>/` are served by the FastAPI app at:

```
http://sunday-album-app.tail006229.ts.net/album/<party_id>
```

The page lists full-resolution photos and lets guests download each one. There
is no password; anyone with the link can access the album.

### Public internet access

By default the Tailscale hostname only resolves inside the tailnet. To make
albums reachable from the public internet, enable Tailscale Funnel on CT 106:

```bash
pct exec 106 -- tailscale funnel --bg 80
```

This makes `https://sunday-album-app.tail006229.ts.net` available publicly and
proxies traffic to the container on port 80. Guests can then open album links
from any network.

## Post-provisioning cleanup

Delete the temporary folders from the Proxmox host after provisioning and deployment are complete. The canonical scripts remain in the projects repo.

## Secrets

- `provision.env`, `sunday-album-app.env`, and `../db/.env` contain database credentials.
- All are listed in `.gitignore` and should never be committed.
- Save passwords in your password manager for redundancy.
- If the database password is lost, reset it on CT 105 with:
  ```bash
  pct exec 105 -- sudo -u postgres psql -c "ALTER USER sunday_album_app WITH PASSWORD 'newpassword';"
  ```
