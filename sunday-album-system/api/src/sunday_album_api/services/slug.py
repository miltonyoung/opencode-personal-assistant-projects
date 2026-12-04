"""Generate URL-safe party IDs from party names."""

import re
import uuid

MAX_LENGTH = 64


def generate_party_id(party_name: str) -> str:
    """Create a readable, URL-safe party ID from a name.

    Examples:
        "Johnson Family"       -> "johnson-family-a1b2c3d4"
        "Sarah's 30th!"        -> "sarahs-30th-9f8e7d6c"
        "  The  Smith Party  " -> "the-smith-party-4b5c6d7e"
    """
    base = (party_name or "").strip().lower()
    if not base:
        base = "party"

    # Replace any run of non-alphanumeric characters with a single dash.
    slug = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    # Collapse multiple dashes.
    slug = re.sub(r"-+", "-", slug)

    if not slug:
        slug = "party"

    suffix = uuid.uuid4().hex[:8]
    candidate = f"{slug}-{suffix}"

    # Trim if the name is very long, preserving the suffix.
    if len(candidate) > MAX_LENGTH:
        max_slug_len = max(MAX_LENGTH - len(suffix) - 1, 8)
        slug = slug[:max_slug_len].rstrip("-")
        candidate = f"{slug}-{suffix}"

    return candidate
