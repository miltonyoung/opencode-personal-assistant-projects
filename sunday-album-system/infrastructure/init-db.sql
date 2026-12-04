-- Sunday Album initial schema
-- Run once after provisioning sundayalbum-db.
--
-- This file represents the final database schema after applying all numbered
-- migrations in db/migrations/ (001 through 005). Use it for fresh databases.
-- If you are upgrading an older database, start from the baseline 001 schema and
-- apply only the migrations it is missing, in order.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE booth (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE party (
    id TEXT PRIMARY KEY,
    event_slug TEXT NOT NULL,
    party_name TEXT NOT NULL,
    contact_name TEXT,
    contact_email TEXT NOT NULL,
    contact_phone TEXT,
    is_walkup BOOLEAN NOT NULL DEFAULT FALSE,
    booth_id TEXT NOT NULL CONSTRAINT fk_party_booth REFERENCES booth(id),
    album_url TEXT,
    album_expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_party_event_booth_id UNIQUE (event_slug, booth_id, id)
);

CREATE TABLE session (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    party_id TEXT NOT NULL REFERENCES party(id),
    booth_id TEXT NOT NULL CONSTRAINT fk_session_booth REFERENCES booth(id),
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at TIMESTAMPTZ
);

CREATE INDEX idx_party_event ON party(event_slug);
CREATE INDEX idx_party_booth ON party(booth_id);
CREATE INDEX idx_party_email ON party(contact_email);
CREATE INDEX idx_party_walkup ON party(is_walkup);
CREATE INDEX idx_session_party ON session(party_id);
CREATE INDEX idx_session_booth ON session(booth_id);
CREATE INDEX idx_session_active ON session(booth_id, ended_at) WHERE ended_at IS NULL;

-- Grant app user full access to existing and future tables in public schema.
-- The provisioning script creates sunday_album_app before running this file.
GRANT USAGE ON SCHEMA public TO sunday_album_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO sunday_album_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO sunday_album_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO sunday_album_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO sunday_album_app;
