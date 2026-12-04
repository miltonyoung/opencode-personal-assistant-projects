"""Pydantic schemas for the Sunday Album API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PartyCreate(BaseModel):
    party_name: str
    contact_email: str
    contact_name: str | None = None
    contact_phone: str | None = None


class PartyUpdate(BaseModel):
    party_name: str | None = None
    contact_name: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None


class WalkUpPartyCreate(BaseModel):
    party_name: str | None = None
    contact_email: str
    contact_name: str | None = None
    contact_phone: str | None = None


class BoothCreate(BaseModel):
    id: str
    name: str
    description: str | None = None


class BoothRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None
    created_at: datetime


class PartyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_slug: str
    party_name: str
    contact_name: str | None
    contact_email: str | None
    contact_phone: str | None
    is_walkup: bool
    booth_id: str
    album_url: str | None
    album_expires_at: datetime | None
    created_at: datetime


class AlbumLinkRead(BaseModel):
    party_id: str
    album_url: str
    expires_at: datetime | None


class SessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    party_id: str
    booth_id: str
    started_at: datetime
    ended_at: datetime | None
