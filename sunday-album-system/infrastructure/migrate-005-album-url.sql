-- Migration 005: add album_url and album_expires_at to party table

BEGIN;

ALTER TABLE party
    ADD COLUMN IF NOT EXISTS album_url TEXT,
    ADD COLUMN IF NOT EXISTS album_expires_at TIMESTAMPTZ;

COMMIT;
