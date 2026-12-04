"""Booth management endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Booth
from ..schemas import BoothCreate, BoothRead

router = APIRouter()


@router.get("/booths", response_model=list[BoothRead])
def list_booths(db: Session = Depends(get_db)) -> list[Booth]:
    return db.query(Booth).order_by(Booth.created_at).all()


@router.post("/booths", response_model=BoothRead, status_code=201)
def create_booth(
    payload: BoothCreate,
    db: Session = Depends(get_db),
) -> Booth:
    existing = db.query(Booth).filter(Booth.id == payload.id).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Booth '{payload.id}' already exists",
        )

    booth = Booth(
        id=payload.id,
        name=payload.name,
        description=payload.description,
    )
    db.add(booth)
    db.commit()
    db.refresh(booth)
    return booth
