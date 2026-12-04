-- Migration: add is_walkup flag to party table
-- Run on sundayalbum-db (CT 105).

ALTER TABLE party
    ADD COLUMN IF NOT EXISTS is_walkup BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_party_walkup ON party(is_walkup);
