-- Migration 002: auto-generated party IDs
-- Run on sundayalbum-db (CT 105) after the initial schema was applied.
--
-- This migration:
--   1. Makes contact_email NOT NULL (matches the updated API schema).
--   2. Adds a unique constraint on (event_slug, booth_id, id) so generated
--      slugs cannot collide within the same event and booth.
--
-- It is idempotent: running it again on an already-migrated database is safe.

-- Backfill any NULL emails before adding the NOT NULL constraint.
UPDATE party SET contact_email = '' WHERE contact_email IS NULL;

DO $$
BEGIN
    -- Make contact_email NOT NULL if it is still nullable.
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_name = 'party'
          AND column_name = 'contact_email'
          AND is_nullable = 'YES'
    ) THEN
        ALTER TABLE party ALTER COLUMN contact_email SET NOT NULL;
    END IF;

    -- Add unique constraint if it does not already exist.
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'uq_party_event_booth_id'
          AND conrelid = 'party'::regclass
    ) THEN
        ALTER TABLE party
            ADD CONSTRAINT uq_party_event_booth_id
            UNIQUE (event_slug, booth_id, id);
    END IF;
END $$;
