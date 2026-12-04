"""Session start/end endpoints."""

import uuid as _uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_booth_id
from ..models import Party, Session as PartySession
from ..schemas import SessionRead
from ..services.active_party import write_active_party, clear_active_party


router = APIRouter()


def _resolve_session_id_from_active(
    session_id: str,
    db: Session,
    booth_id: str,
) -> str:
    """Allow 'active' as an alias for the currently active session's ID."""
    if session_id.lower() == "active":
        active = (
            db.query(PartySession)
            .filter(
                PartySession.booth_id == booth_id,
                PartySession.ended_at.is_(None),
            )
            .first()
        )
        if not active:
            raise HTTPException(status_code=404, detail="No active session")
        return str(active.id)
    return session_id


@router.post("/sessions/start", response_model=SessionRead, status_code=201)
def start_session(
    party_id: str,
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> PartySession:
    party = (
        db.query(Party)
        .filter(Party.id == party_id, Party.booth_id == booth_id)
        .first()
    )
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")

    active = (
        db.query(PartySession)
        .filter(
            PartySession.booth_id == booth_id,
            PartySession.ended_at.is_(None),
        )
        .first()
    )
    if active:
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
    db.refresh(session)

    write_active_party(party.id, booth_id)
    return session


@router.post("/sessions/{session_id}/end", response_model=SessionRead)
def end_session(
    session_id: str,
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> PartySession:
    session_id = _resolve_session_id_from_active(session_id, db, booth_id)

    try:
        session_uuid = _uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")

    session = db.query(PartySession).filter(PartySession.id == session_uuid).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.ended_at is not None:
        raise HTTPException(status_code=409, detail="Session already ended")

    session.ended_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(session)

    clear_active_party(booth_id)
    return session


@router.get("/sessions/active", response_model=SessionRead | None)
def get_active_session(
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> PartySession | None:
    return (
        db.query(PartySession)
        .filter(
            PartySession.booth_id == booth_id,
            PartySession.ended_at.is_(None),
        )
        .first()
    )
