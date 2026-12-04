-- Migration 004: add explicit booth table
-- Run on sundayalbum-db (CT 105).
--
-- Booths are physical equipment kits, not locations. Creating a booth is an
-- explicit act tied to buying/deploying hardware, so this migration seeds any
-- booth IDs already referenced by party/session rows, then adds foreign keys.
--
-- This migration is idempotent: running it again on an already-migrated
-- database is safe.

CREATE TABLE IF NOT EXISTS booth (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Seed existing booth IDs referenced by parties or sessions.
INSERT INTO booth (id, name, description)
SELECT DISTINCT booth_id, booth_id, 'Auto-seeded from existing party/session data'
FROM (
    SELECT booth_id FROM party
    UNION
    SELECT booth_id FROM session
) AS existing
ON CONFLICT (id) DO NOTHING;

DO $$
BEGIN
    -- Add foreign key from party to booth if it does not already exist.
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_party_booth'
          AND conrelid = 'party'::regclass
    ) THEN
        ALTER TABLE party
            ADD CONSTRAINT fk_party_booth
            FOREIGN KEY (booth_id) REFERENCES booth(id);
    END IF;

    -- Add foreign key from session to booth if it does not already exist.
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_session_booth'
          AND conrelid = 'session'::regclass
    ) THEN
        ALTER TABLE session
            ADD CONSTRAINT fk_session_booth
            FOREIGN KEY (booth_id) REFERENCES booth(id);
    END IF;
END $$;
