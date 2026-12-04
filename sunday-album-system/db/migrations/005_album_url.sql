-- Migration 005: add album_url and album_expires_at to party table
-- Run on sundayalbum-db (CT 105).
--
-- These columns store the generated Synology File Station share link for the
-- party folder and its expiration time.
--
-- This migration is idempotent: running it again on an already-migrated
-- database is safe.

BEGIN;

ALTER TABLE party
    ADD COLUMN IF NOT EXISTS album_url TEXT,
    ADD COLUMN IF NOT EXISTS album_expires_at TIMESTAMPTZ;

COMMIT;
