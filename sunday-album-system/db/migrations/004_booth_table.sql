-- Migration: add explicit booth table
-- Run on sundayalbum-db (CT 105).
--
-- Booths are physical equipment kits, not locations. Creating a booth is an
-- explicit act tied to buying/deploying hardware, so this migration seeds any
-- booth IDs already referenced by party/session rows, then adds foreign keys.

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

-- Add foreign key references. If any orphaned booth_ids exist, this will fail
-- and you'll need to clean them up or create booth records first.
ALTER TABLE party
    ADD CONSTRAINT fk_party_booth FOREIGN KEY (booth_id) REFERENCES booth(id);

ALTER TABLE session
    ADD CONSTRAINT fk_session_booth FOREIGN KEY (booth_id) REFERENCES booth(id);
