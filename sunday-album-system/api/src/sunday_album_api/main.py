"""FastAPI app entry point for Sunday Album check-in service."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .database import engine, Base
from .routers import albums, booths, health, parties, sessions

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Sunday Album Check-in API",
    description="Booth check-in service for Sunday Album events",
    version="0.1.0",
)

_static_dir = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=_static_dir), name="static")

app.include_router(health.router, tags=["health"])
app.include_router(booths.router, tags=["booths"])
app.include_router(parties.router, tags=["parties"])
app.include_router(sessions.router, tags=["sessions"])
app.include_router(albums.router, tags=["albums"])


@app.get("/")
def root() -> FileResponse:
    return FileResponse(_static_dir / "index.html")


@app.get("/ui")
def ui() -> FileResponse:
    return FileResponse(_static_dir / "index.html")
