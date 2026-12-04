"""SQLAlchemy models for Sunday Album."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from .database import Base


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class Booth(Base):
    __tablename__ = "booth"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=now_utc)


class Party(Base):
    __tablename__ = "party"

    id = Column(String, primary_key=True, index=True)
    event_slug = Column(String, nullable=False, index=True)
    party_name = Column(String, nullable=False)
    contact_name = Column(String, nullable=True)
    contact_email = Column(String, nullable=False, index=True)
    contact_phone = Column(String, nullable=True)
    is_walkup = Column(Boolean, nullable=False, default=False, index=True)
    booth_id = Column(String, ForeignKey("booth.id"), nullable=False, index=True)
    album_url = Column(String, nullable=True)
    album_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=now_utc)

    __table_args__ = (
        UniqueConstraint("event_slug", "booth_id", "id", name="uq_party_event_booth_id"),
    )

    booth = relationship("Booth")


class Session(Base):
    __tablename__ = "session"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    party_id = Column(String, ForeignKey("party.id"), nullable=False, index=True)
    booth_id = Column(String, ForeignKey("booth.id"), nullable=False, index=True)
    started_at = Column(DateTime(timezone=True), nullable=False, default=now_utc)
    ended_at = Column(DateTime(timezone=True), nullable=True)

    booth = relationship("Booth")
