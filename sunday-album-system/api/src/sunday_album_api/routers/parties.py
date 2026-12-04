"""Party CRUD endpoints."""

import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_booth_id
from ..models import Booth, Party, Session as PartySession
from ..schemas import PartyCreate, PartyRead, PartyUpdate, WalkUpPartyCreate
from ..services.active_party import clear_active_party, read_active_party
from ..services.slug import generate_party_id

router = APIRouter()

EVENT_SLUG = os.environ.get("EVENT_SLUG", "unknown-event")


def _unique_party_id(db: Session, party_name: str, event_slug: str, booth_id: str) -> str:
    candidate = generate_party_id(party_name)
    while db.query(Party).filter(
        Party.id == candidate,
        Party.event_slug == event_slug,
        Party.booth_id == booth_id,
    ).first():
        candidate = generate_party_id(party_name)
    return candidate


@router.get("/parties", response_model=list[PartyRead])
def list_parties(
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> list[Party]:
    return (
        db.query(Party)
        .filter(Party.event_slug == EVENT_SLUG, Party.booth_id == booth_id)
        .order_by(Party.created_at)
        .all()
    )


@router.post("/parties", response_model=PartyRead, status_code=201)
def create_party(
    payload: PartyCreate,
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> Party:
    party_id = _unique_party_id(db, payload.party_name, EVENT_SLUG, booth_id)

    party = Party(
        id=party_id,
        event_slug=EVENT_SLUG,
        party_name=payload.party_name,
        contact_name=payload.contact_name,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        is_walkup=False,
        booth_id=booth_id,
    )
    db.add(party)
    db.commit()
    db.refresh(party)
    return party


@router.post("/parties/walk-up", response_model=PartyRead, status_code=201)
def create_walk_up_party(
    payload: WalkUpPartyCreate,
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> Party:
    from datetime import datetime, timezone
    from ..services.active_party import write_active_party

    party_name = (payload.party_name or "Walk-Up Guest").strip()
    if not party_name:
        party_name = "Walk-Up Guest"

    party_id = _unique_party_id(db, party_name, EVENT_SLUG, booth_id)

    party = Party(
        id=party_id,
        event_slug=EVENT_SLUG,
        party_name=party_name,
        contact_name=payload.contact_name,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        is_walkup=True,
        booth_id=booth_id,
    )
    db.add(party)

    active = (
        db.query(PartySession)
        .filter(
            PartySession.booth_id == booth_id,
            PartySession.ended_at.is_(None),
        )
        .first()
    )
    if active:
        # A regular session is currently active; refuse to interrupt it.
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"Another session is already active: {active.party_id}",
        )

    session = PartySession(
        party_id=party.id,
        booth_id=booth_id,
        started_at=datetime.now(timezone.utc),
        ended_at=None,
    )
    db.add(session)
    db.commit()
    db.refresh(party)

    write_active_party(party.id, booth_id)
    return party


@router.get("/parties/{party_id}", response_model=PartyRead)
def get_party(
    party_id: str,
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> Party:
    party = (
        db.query(Party)
        .filter(Party.id == party_id, Party.booth_id == booth_id)
        .first()
    )
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    return party


@router.put("/parties/{party_id}", response_model=PartyRead)
def update_party(
    party_id: str,
    payload: PartyUpdate,
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> Party:
    party = (
        db.query(Party)
        .filter(Party.id == party_id, Party.booth_id == booth_id)
        .first()
    )
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")

    for field in ("party_name", "contact_name", "contact_email", "contact_phone"):
        value = getattr(payload, field)
        if value is not None:
            setattr(party, field, value)

    db.commit()
    db.refresh(party)
    return party


@router.delete("/parties/{party_id}", status_code=204)
def delete_party(
    party_id: str,
    force: bool = False,
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> None:
    party = (
        db.query(Party)
        .filter(Party.id == party_id, Party.booth_id == booth_id)
        .first()
    )
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")

    session_count = db.query(PartySession).filter(PartySession.party_id == party_id).count()
    if session_count > 0 and not force:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot delete party with {session_count} session(s). End sessions and retry, or use ?force=true.",
        )

    if force:
        active_sessions = (
            db.query(PartySession)
            .filter(PartySession.party_id == party_id, PartySession.ended_at.is_(None))
            .count()
        )
        db.query(PartySession).filter(PartySession.party_id == party_id).delete()

    db.delete(party)
    db.commit()

    if force and active_sessions > 0:
        # Prevent Capture One from continuing to tag for a deleted party.
        current = read_active_party(booth_id)
        if current == party_id:
            clear_active_party(booth_id)

    return None
