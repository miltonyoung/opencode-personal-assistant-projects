"""Public album gallery for a party."""

import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_booth_id
from ..models import Party
from ..schemas import AlbumLinkRead
from ..services import dsm

router = APIRouter()

ALBUM_PHOTO_ROOT = Path(os.environ.get("ALBUM_PHOTO_ROOT", "/Volumes/sunday_album/parties"))
ALLOWED_EXTENSIONS = {".jpg", ".jpeg"}


def _party_dir(party_id: str) -> Path:
    return ALBUM_PHOTO_ROOT / party_id


def _safe_filename(filename: str) -> str:
    return Path(filename).name


def _image_files(party_dir: Path):
    if not party_dir.exists():
        return []
    return sorted(
        f for f in party_dir.iterdir()
        if f.is_file() and f.suffix.lower() in ALLOWED_EXTENSIONS
    )


ALBUM_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Sunday Album — {party_id}</title>
  <style>
    :root {{
      --bg: #f5f5f7;
      --surface: #ffffff;
      --text: #1c1c1e;
      --muted: #8e8e93;
      --primary: #007aff;
      --border: #e5e5ea;
      --radius: 14px;
      --shadow: 0 2px 12px rgba(0,0,0,0.08);
    }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
    }}
    header {{
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 18px 16px;
      position: sticky;
      top: 0;
      z-index: 10;
    }}
    .container {{
      max-width: 900px;
      margin: 0 auto;
      padding: 16px;
    }}
    h1 {{
      margin: 0;
      font-size: 1.5rem;
    }}
    .subtitle {{
      margin: 6px 0 0;
      color: var(--muted);
    }}
    .count {{
      margin: 0 0 18px;
      color: var(--muted);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
      gap: 16px;
    }}
    .photo {{
      display: block;
      background: var(--surface);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow: hidden;
      text-decoration: none;
      color: inherit;
    }}
    .photo img {{
      display: block;
      width: 100%;
      aspect-ratio: 4 / 5;
      object-fit: cover;
    }}
    .photo .label {{
      padding: 10px 12px;
      font-size: 0.9rem;
      color: var(--muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .empty {{
      text-align: center;
      padding: 48px 16px;
      color: var(--muted);
    }}
    .download-all {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: var(--primary);
      color: white;
      text-decoration: none;
      padding: 12px 18px;
      border-radius: 12px;
      font-weight: 600;
      margin-bottom: 16px;
    }}
    @media (min-width: 640px) {{
      .grid {{
        grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
      }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="container">
      <h1>Sunday Album</h1>
      <p class="subtitle">Album: {party_id}</p>
    </div>
  </header>
  <main class="container">
    <p class="count">{count} photo(s)</p>
    {content}
  </main>
</body>
</html>
"""


@router.get("/album/{party_id}", response_class=HTMLResponse)
def album_gallery(party_id: str, request: Request) -> str:
    party_dir = _party_dir(party_id)
    files = _image_files(party_dir)
    base_url = str(request.url_for("album_gallery", party_id=party_id)).rstrip("/")

    if not files:
        content = '<div class="empty"><p>No photos in this album yet.</p></div>'
    else:
        items = []
        for f in files:
            raw_url = f"{base_url}/raw/{f.name}"
            download_url = f"{base_url}/download/{f.name}"
            items.append(
                f'<a class="photo" href="{download_url}" download>'
                f'<img src="{raw_url}" alt="{f.name}" loading="lazy"></a>'
            )
        content = f'<div class="grid">{"".join(items)}</div>'

    return ALBUM_TEMPLATE.format(
        party_id=party_id,
        count=len(files),
        content=content,
    )


@router.get("/album/{party_id}/raw/{filename}")
def album_raw(party_id: str, filename: str) -> FileResponse:
    party_dir = _party_dir(party_id)
    file_path = (party_dir / _safe_filename(filename)).resolve()
    # Ensure the resolved path is still inside the party directory.
    if not str(file_path).startswith(str(party_dir.resolve())):
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Photo not found")
    return FileResponse(file_path, media_type="image/jpeg")


@router.get("/album/{party_id}/download/{filename}")
def album_download(party_id: str, filename: str) -> FileResponse:
    party_dir = _party_dir(party_id)
    file_path = (party_dir / _safe_filename(filename)).resolve()
    if not str(file_path).startswith(str(party_dir.resolve())):
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Photo not found")
    return FileResponse(
        file_path,
        media_type="image/jpeg",
        filename=filename,
        content_disposition_type="attachment",
    )


@router.post("/album/{party_id}/link", response_model=AlbumLinkRead)
def create_album_link(
    party_id: str,
    booth_id: str = Depends(get_booth_id),
    db: Session = Depends(get_db),
) -> dict:
    """Create a public DSM File Station share link for a party's photo folder.

    The returned URL is meant to be shared with guests. Files are served
    directly from the Synology NAS.
    """
    party = db.query(Party).filter(
        Party.id == party_id,
        Party.booth_id == booth_id,
    ).first()
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")

    # Ensure the party's photo folder exists on the SMB share before asking DSM
    # to create a public share link for it.
    _party_dir(party_id).mkdir(parents=True, exist_ok=True)

    album_url, expires_at = dsm.create_party_album_link(party_id)
    party.album_url = album_url
    party.album_expires_at = expires_at
    db.commit()

    return {
        "party_id": party_id,
        "album_url": album_url,
        "expires_at": expires_at,
    }
