# Sunday Album Database

Sunday Album uses a dedicated PostgreSQL database on CT `sundayalbum-db`, reachable over Tailscale.

## Host

- **CT:** `105` (`sundayalbum-db`)
- **Network:** Tailscale (same tailnet as Jarvis/Resolve CTs)
- **Tailscale hostname:** `sundayalbum-db.tail006229.ts.net`
- **Database name:** `sunday_album`
- **Default user:** `sunday_album_app`
- **Port:** 5432

## Tables

### `party`

A party is a paying group (e.g., a birthday party) that uses the booth.

| Column | Type | Notes |
|---|---|---|
| `id` | `TEXT PRIMARY KEY` | URL-safe slug, e.g. `smith-party-001` |
| `event_slug` | `TEXT NOT NULL` | Event folder name, e.g. `2026-12-15-skateland` |
| `party_name` | `TEXT NOT NULL` | Display name, e.g. `Smith Birthday` |
| `contact_name` | `TEXT` | Host contact name |
| `contact_email` | `TEXT` | Where to send gallery link |
| `contact_phone` | `TEXT` | Optional SMS backup |
| `booth_id` | `TEXT NOT NULL` | Booth that created this party, e.g. `booth-1` |
| `created_at` | `TIMESTAMPTZ DEFAULT now()` | |

### `session`

A session is one contiguous time window when a party is actively using the booth. A party may have multiple sessions.

| Column | Type | Notes |
|---|---|---|
| `id` | `UUID PRIMARY KEY DEFAULT gen_random_uuid()` | |
| `party_id` | `TEXT NOT NULL REFERENCES party(id)` | |
| `booth_id` | `TEXT NOT NULL` | |
| `started_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | |
| `ended_at` | `TIMESTAMPTZ` | NULL means currently active |

## Initial schema SQL

See `migrations/001_initial_schema.sql`.

## Migrations

We use **Alembic** with SQLAlchemy. Migrations live in `api/alembic/versions/`.

### Create a migration

```bash
cd api
uv run alembic revision --autogenerate -m "add gallery_url to party"
```

### Apply migrations

```bash
cd api
uv run alembic upgrade head
```

### Connection string

```bash
postgresql://sunday_album_app:<password>@sundayalbum-db.tail006229.ts.net:5432/sunday_album
```

Store credentials in environment variables, not in code:

```bash
export DATABASE_URL="postgresql://sunday_album_app:<password>@sundayalbum-db.tail006229.ts.net:5432/sunday_album"
```

## Provisioning plan

1. Run `sunday-album-system/infrastructure/provision-sundayalbum-db.sh` as root on the Proxmox host.
2. Authenticate Tailscale on CT 105 when prompted.
3. Verify `sundayalbum-db.tail006229.ts.net` resolves and PostgreSQL accepts connections.
4. Run initial Alembic migration from `sunday-album-system/api/`.
5. Verify connection from the booth Mac over Tailscale.

## Notes

- `party.id` is chosen by the application, not auto-generated, because it is embedded in photo keywords and folder paths.
- `session.ended_at` being NULL indicates the active session. The booth app enforces only one active session per booth at a time.
- Indexes support fast lookups by event, booth, and active session.
