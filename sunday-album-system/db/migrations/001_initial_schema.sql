-- Sunday Album initial schema
-- Database: sunday_album
--
-- This is the baseline schema. New databases are typically provisioned with
-- infrastructure/init-db.sql, which already includes all migrations applied.
-- If you are upgrading an older database, apply migrations 002-005 in order.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE party (
    id TEXT PRIMARY KEY,
    event_slug TEXT NOT NULL,
    party_name TEXT NOT NULL,
    contact_name TEXT,
    contact_email TEXT,
    contact_phone TEXT,
    booth_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE session (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    party_id TEXT NOT NULL REFERENCES party(id),
    booth_id TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at TIMESTAMPTZ
);

CREATE INDEX idx_party_event ON party(event_slug);
CREATE INDEX idx_party_booth ON party(booth_id);
CREATE INDEX idx_party_email ON party(contact_email);
CREATE INDEX idx_session_party ON session(party_id);
CREATE INDEX idx_session_booth ON session(booth_id);
CREATE INDEX idx_session_active ON session(booth_id, ended_at) WHERE ended_at IS NULL;

-- The provisioning script creates this user before running the schema.
GRANT USAGE ON SCHEMA public TO sunday_album_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO sunday_album_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO sunday_album_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO sunday_album_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO sunday_album_app;
