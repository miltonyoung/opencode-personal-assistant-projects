"""Create public Synology DSM File Station share links for party albums."""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DSM_BASE_URL = os.environ.get("DSM_BASE_URL", "").rstrip("/")
DSM_USER = os.environ.get("DSM_USER", "")
DSM_PASSWORD = os.environ.get("DSM_PASSWORD", "")
DSM_VERIFY_SSL = os.environ.get("DSM_VERIFY_SSL", "true").lower() in ("1", "true", "yes")
PUBLIC_ALBUM_HOST = os.environ.get("PUBLIC_ALBUM_HOST", "").rstrip("/")
SHARE_LINK_EXPIRE_DAYS = int(os.environ.get("SHARE_LINK_EXPIRE_DAYS", "30"))

# Path inside DSM File Station to the party folders.
DSM_ALBUM_ROOT = os.environ.get("DSM_ALBUM_ROOT", "/sunday_album/parties")


def _session() -> requests.Session:
    s = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[500, 502, 503, 504],
    )
    s.mount("http://", HTTPAdapter(max_retries=retries))
    s.mount("https://", HTTPAdapter(max_retries=retries))
    return s


def _api_info(session: requests.Session) -> dict:
    url = f"{DSM_BASE_URL}/webapi/query.cgi"
    params = {
        "api": "SYNO.API.Info",
        "version": "1",
        "method": "query",
        "query": "SYNO.API.Auth,SYNO.FileStation.Sharing",
    }
    r = session.get(url, params=params, verify=DSM_VERIFY_SSL, timeout=20)
    r.raise_for_status()
    data = r.json()
    if not data.get("success"):
        raise RuntimeError(f"DSM API.Info failed: {data}")
    return data.get("data", {})


def _authenticate(session: requests.Session, auth_api: str, auth_version: int) -> str:
    url = f"{DSM_BASE_URL}/webapi/{auth_api}"
    params = {
        "api": "SYNO.API.Auth",
        "version": str(auth_version),
        "method": "login",
        "account": DSM_USER,
        "passwd": DSM_PASSWORD,
        "session": "FileStation",
        "format": "cookie",
    }
    r = session.get(url, params=params, verify=DSM_VERIFY_SSL, timeout=20)
    r.raise_for_status()
    data = r.json()
    if not data.get("success"):
        raise RuntimeError(f"DSM authentication failed: {data}")
    return data["data"]["sid"]


def _sharing_api_info(info: dict) -> tuple[str, int]:
    sharing = info.get("SYNO.FileStation.Sharing", {})
    path = sharing.get("path", "entry.cgi")
    version = max(
        int(v) for v in sharing.get("maxVersion", "1").split(",")
    ) if isinstance(sharing.get("maxVersion"), str) else int(sharing.get("maxVersion", 1))
    return path, version


def _auth_api_info(info: dict) -> tuple[str, int]:
    auth = info.get("SYNO.API.Auth", {})
    path = auth.get("path", "auth.cgi")
    version = int(auth.get("maxVersion", 6))
    return path, version


def _create_share_link(
    session: requests.Session,
    sharing_path: str,
    sharing_version: int,
    dsm_file_path: str,
    name: str,
) -> str:
    url = f"{DSM_BASE_URL}/webapi/{sharing_path}"
    expire_days = SHARE_LINK_EXPIRE_DAYS
    expire_date = (datetime.now(timezone.utc) + timedelta(days=expire_days)).strftime("%Y-%m-%d")

    params = {
        "api": "SYNO.FileStation.Sharing",
        "version": str(sharing_version),
        "method": "create",
        "path": dsm_file_path,
        "name": name,
        "expire_days": expire_days,
        "date_format": "YYYY-MM-DD",
    }

    r = session.get(url, params=params, verify=DSM_VERIFY_SSL, timeout=30)
    r.raise_for_status()
    data = r.json()
    if not data.get("success"):
        raise RuntimeError(f"DSM share link creation failed: {data}")

    links = data.get("data", {}).get("links", [])
    if not links:
        raise RuntimeError("DSM did not return any share links")

    return links[0].get("url", "")


def _rewrite_share_url(dsm_url: str) -> str:
    """Rewrite the DSM share URL to use the public album host if configured."""
    if not PUBLIC_ALBUM_HOST:
        return dsm_url
    if not dsm_url:
        return dsm_url
    # dsm_url looks like https://gringotts.tail006229.ts.net:5001/fsredirect/abc123
    # or https://.../sharing/abc123 depending on DSM version.
    parsed = requests.utils.urlparse(dsm_url)
    return f"{PUBLIC_ALBUM_HOST}{parsed.path}"


def create_party_album_link(party_id: str) -> tuple[str, Optional[datetime]]:
    """Create or recreate a public DSM share link for a party folder.

    Returns (public_url, expiration_utc).
    """
    if not DSM_BASE_URL:
        raise RuntimeError("DSM_BASE_URL environment variable is not set")
    if not DSM_USER or not DSM_PASSWORD:
        raise RuntimeError("DSM_USER and DSM_PASSWORD environment variables are required")

    session = _session()
    info = _api_info(session)
    auth_path, auth_version = _auth_api_info(info)
    _authenticate(session, auth_path, auth_version)
    sharing_path, sharing_version = _sharing_api_info(info)

    dsm_path = str(PurePosixPath(DSM_ALBUM_ROOT) / party_id)
    dsm_url = _create_share_link(session, sharing_path, sharing_version, dsm_path, party_id)

    expires_at = datetime.now(timezone.utc) + timedelta(days=SHARE_LINK_EXPIRE_DAYS)
    public_url = _rewrite_share_url(dsm_url)
    return public_url, expires_at
