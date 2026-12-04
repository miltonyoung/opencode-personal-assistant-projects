"""Read/write the active_party.txt signal file for Capture One.

This file lives on the mounted Synology SMB share so the tether Mac, the iPad,
and any booth helper can all see the same active party signal.

For multi-booth support, each booth has its own active_party.txt under
/Volumes/sunday_album/booth/<booth_id>/active_party.txt.
"""

import os
from pathlib import Path

# Default assumes the Synology 'sunday_album' share on gringotts.tail006229.ts.net
# is mounted at /Volumes/sunday_album.
DEFAULT_SHARE_ROOT = Path("/Volumes/sunday_album/booth")
SHARE_ROOT = Path(os.environ.get("ACTIVE_PARTY_SHARE_ROOT", DEFAULT_SHARE_ROOT))


def _active_party_path(booth_id: str) -> Path:
    return SHARE_ROOT / booth_id / "active_party.txt"


def _ensure_parent_dir(booth_id: str) -> None:
    _active_party_path(booth_id).parent.mkdir(parents=True, exist_ok=True)


def write_active_party(party_id: str, booth_id: str) -> None:
    path = _active_party_path(booth_id)
    _ensure_parent_dir(booth_id)
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text(party_id + "\n", encoding="utf-8")
    temp_path.replace(path)


def clear_active_party(booth_id: str) -> None:
    path = _active_party_path(booth_id)
    _ensure_parent_dir(booth_id)
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text("\n", encoding="utf-8")
    temp_path.replace(path)


def read_active_party(booth_id: str) -> str:
    path = _active_party_path(booth_id)
    try:
        text = path.read_text(encoding="utf-8").strip()
        return text or "unassigned"
    except FileNotFoundError:
        return "unassigned"
