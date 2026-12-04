"""Shared FastAPI dependencies."""

import os

from fastapi import Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from .database import get_db
from .models import Booth

DEFAULT_BOOTH_ID = os.environ.get("BOOTH_ID")


def get_booth_id(
    booth_id: str | None = Query(
        None,
        description="Booth identifier. Required if BOOTH_ID env var is not set.",
    ),
    x_booth_id: str | None = Header(
        None,
        alias="X-Booth-ID",
        description="Optional booth identifier header.",
    ),
    db: Session = Depends(get_db),
) -> str:
    """Resolve booth_id from query param, header, or env fallback and validate it exists."""
    resolved = booth_id or x_booth_id or DEFAULT_BOOTH_ID
    if not resolved:
        raise HTTPException(
            status_code=400,
            detail="booth_id is required. Pass it as ?booth_id=... or X-Booth-ID header, or set BOOTH_ID env var.",
        )

    # Validate the booth exists in the database.
    if not db.query(Booth).filter(Booth.id == resolved).first():
        raise HTTPException(
            status_code=400,
            detail=f"Booth '{resolved}' does not exist. Create it first via POST /booths.",
        )

    return resolved
