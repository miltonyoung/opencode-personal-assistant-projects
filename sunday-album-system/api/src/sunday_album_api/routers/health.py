"""Health check endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_booth_id
from ..services.active_party import read_active_party, _active_party_path

router = APIRouter()


@router.get("/health")
def health(
    db: Session = Depends(get_db),
    booth_id: str = Depends(get_booth_id),
) -> dict:
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
        db_error = None
    except Exception as e:
        db_ok = False
        db_error = str(e)

    active_party_path = _active_party_path(booth_id)
    active_party = read_active_party(booth_id)
    active_party_file_exists = active_party_path.exists()

    return {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else f"error: {db_error}",
        "booth_id": booth_id,
        "active_party_file": str(active_party_path),
        "active_party_file_exists": active_party_file_exists,
        "active_party": active_party,
    }
