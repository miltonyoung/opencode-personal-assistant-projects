# Sunday Album Infrastructure

Provisioning scripts and reference files for the Sunday Album technical stack.

> **Path placeholders:** Instructions below use `/path/to/sunday-album-system/` as a placeholder for wherever you cloned this repo. Replace it with the real path on your machine.

## What this folder does

- `proxmox/` — create CT 105 (database) and CT 106 (API) on Proxmox.
- `deploy/` — deploy or update the FastAPI app on CT 106.
- `env/` — holds generated env files with secrets. These are **not committed** to git.
- `init-db.sql` — complete database schema (all migrations 001-005 already applied), run once per fresh CT 105.


## Files

| File | Purpose |
|---|---|
| `proxmox/provision-sundayalbum-db.sh` | Proxmox CT provisioning script for `sundayalbum-db` (CT 105) |
| `proxmox/provision-sunday-album-app.sh` | Proxmox CT provisioning script for `sunday-album-app` (CT 106) |
| `deploy/deploy-sunday-album-app.sh` | Deploy the FastAPI app to CT 106 |
| `deploy/deploy-sunday-album-app-env-example.sh` | Helper to generate `env/sunday-album-app.env` from the example template |
| `init-db.sql` | Complete PostgreSQL schema for fresh CT 105 (includes all migrations) |
| `env/provision.env` | Generated database password for CT 105. **Not committed.** |
| `env/sunday-album-app.env` | API environment variables for CT 106. **Not committed.** |
| `env/sunday-album-app.env.example` | Example template for the API env file |
| `../db/migrations/002_auto_party_id.sql` | Migration: auto-generate party IDs and enforce email NOT NULL |
| `../db/migrations/003_walkup_flag.sql` | Migration: add is_walkup flag to party table |
| `../db/migrations/004_booth_table.sql` | Migration: add explicit booth table and foreign keys |
| `../db/migrations/005_album_url.sql` | Migration: add album_url and album_expires_at to party |

## Provisioning `sundayalbum-db` (CT 105)

> ⚠️ One-time use on Proxmox: copy this folder to the host, run the scripts, then delete it from the host to avoid leaving secrets behind. The canonical copy remains in the projects repo.

1. Copy this folder to the Proxmox host (do not mount the projects repo persistently):
   ```bash
   rsync -av /path/to/sunday-album-system/infrastructure/ root@proxmox:/tmp/sundayalbum-db-infra/
   ```
2. Ensure `env/provision.env` exists with `DB_PASSWORD=<secret>`.
3. Run as root:
   ```bash
   cd /tmp/sundayalbum-db-infra
   chmod +x proxmox/provision-sundayalbum-db.sh
   ./proxmox/provision-sundayalbum-db.sh
   ```
4. Authenticate Tailscale when the script prints the auth URL:
   ```bash
   pct exec 105 -- tailscale up
   ```
5. Run the complete schema:
   ```bash
   pct exec 105 -- sudo -u postgres psql sunday_album -f /tmp/sundayalbum-db-infra/init-db.sql
   ```
   `init-db.sql` already represents the final state of migrations 001-005, so no further migration step is needed for a fresh database.
6. (Only when upgrading an older CT) Apply any pending migration files from `db/migrations/`.
   First copy them into the temporary folder, then run them in order:
   ```bash
   cp -r /path/to/sunday-album-system/db/migrations /tmp/sundayalbum-db-infra/
   pct exec 105 -- sudo -u postgres psql sunday_album -f /tmp/sundayalbum-db-infra/migrations/002_auto_party_id.sql
   pct exec 105 -- sudo -u postgres psql sunday_album -f /tmp/sundayalbum-db-infra/migrations/003_walkup_flag.sql
   pct exec 105 -- sudo -u postgres psql sunday_album -f /tmp/sundayalbum-db-infra/migrations/004_booth_table.sql
   pct exec 105 -- sudo -u postgres psql sunday_album -f /tmp/sundayalbum-db-infra/migrations/005_album_url.sql
   ```
   All migrations are idempotent; applying one that is already present will no-op safely.
7. Verify the Tailscale MagicDNS hostname resolves:
   ```bash
   ping sundayalbum-db.tail006229.ts.net
   ```
8. Delete the temporary folder:
   ```bash
   rm -rf /tmp/sundayalbum-db-infra
   ```

## Applying future database migrations

If the schema changes after initial provisioning, copy the migration file to the Proxmox host and run it against CT 105:

```bash
pct exec 105 -- sudo -u postgres psql sunday_album -f /path/to/sunday-album-system/db/migrations/NNN_description.sql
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
3. Ensure `env/sunday-album-app.env` exists with the correct `DATABASE_URL`, `BOOTH_ID`, `EVENT_SLUG`, `ACTIVE_PARTY_SHARE_ROOT`, and `ALBUM_PHOTO_ROOT`.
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
   chmod +x proxmox/provision-sunday-album-app.sh
   ./proxmox/provision-sunday-album-app.sh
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
   chmod +x deploy/deploy-sunday-album-app.sh
   ./deploy/deploy-sunday-album-app.sh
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

See `../booth/scripts/mount-smb-share.sh` and `../docs/plans/capture-one-auto-export-plan.md` for
the booth-side setup steps.

## Guest album access

Photos copied to `ALBUM_PHOTO_ROOT/<party_id>/` are routed to the Synology NAS.
The FastAPI app can create a public DSM File Station share link for each party
folder:

```bash
curl -X POST "http://sunday-album-app.tail006229.ts.net/album/<party_id>/link?booth_id=booth-1"
```

The returned URL points to the Synology and lets guests download full-resolution
files directly from the NAS. No password is required on the share link.

### Public internet access

By default the FastAPI app only resolves inside the tailnet. To make share links
reachable from the public internet, expose the Synology using one of:

- **Cloudflare Tunnel** pointing `download.sundayalbum.co` to the Synology on
  port 443/5001. This avoids opening router ports and gives automatic HTTPS.
- **Synology DDNS + QuickConnect**, or
- **Port forwarding + Let's Encrypt** on the router.

Set `PUBLIC_ALBUM_HOST=https://download.sundayalbum.co` in `env/sunday-album-app.env`
so the API rewrites the DSM share URL to use that public host. If it is omitted,
the raw DSM share URL is returned.

When using the Synology over Tailscale MagicDNS (e.g. `https://gringotts.tail006229.ts.net:5001`)
the DSM certificate is self-signed, so set `DSM_VERIFY_SSL=false` in the env file.
Once you move to a publicly trusted certificate on `download.sundayalbum.co`, you
can set it back to `true`.

## Post-provisioning cleanup

Delete the temporary folders from the Proxmox host after provisioning and deployment are complete. The canonical scripts remain in the projects repo.

## Secrets

- `env/provision.env`, `env/sunday-album-app.env`, and `../db/.env` contain database credentials.
- All are listed in `.gitignore` and should never be committed.
- Save passwords in your password manager for redundancy.
- If the database password is lost, reset it on CT 105 with:
  ```bash
  pct exec 105 -- sudo -u postgres psql -c "ALTER USER sunday_album_app WITH PASSWORD 'newpassword';"
  ```
