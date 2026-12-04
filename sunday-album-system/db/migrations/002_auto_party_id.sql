-- Migration: auto-generated party IDs
-- Run on sundayalbum-db (CT 105) after the initial schema was applied.
--
-- This migration:
--   1. Makes contact_email NOT NULL (matches the updated API schema).
--   2. Adds a unique constraint on (event_slug, booth_id, id) so generated
--      slugs cannot collide within the same event and booth.
--
-- If any existing rows have NULL contact_email, update them first or this
-- migration will fail. You can backfill with:
--   UPDATE party SET contact_email = '' WHERE contact_email IS NULL;

-- Backfill any NULL emails before adding the NOT NULL constraint.
UPDATE party SET contact_email = '' WHERE contact_email IS NULL;

ALTER TABLE party
    ALTER COLUMN contact_email SET NOT NULL,
    ADD CONSTRAINT uq_party_event_booth_id UNIQUE (event_slug, booth_id, id);
