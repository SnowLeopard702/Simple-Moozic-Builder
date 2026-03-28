"""String sanitization and ID generation utilities.

Handles Unicode normalization, PZ-safe identifiers, song stem cleaning,
and display name helpers.

Public API:
    safe_song_stem(name) -> str
    sanitize_id(value) -> str
    unique_sanitize_id(value, used_ids) -> str
    display_name_from_file(path) -> str
    _pz_safe_display_text(value) -> str
    _safe_audio_output_name(track_key, side_b) -> str
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path


def safe_song_stem(name: str) -> str:
    """Return a filesystem-safe stem from a song display name.

    Strips illegal filename characters, trims trailing dots/spaces.
    Falls back to "New Song" for empty or whitespace-only input.

    Args:
        name: Raw song display name.

    Returns:
        Cleaned stem suitable for use as a filename (without extension).
    """
    stem = (name or "").strip()
    if not stem:
        stem = "New Song"
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "", stem)
    stem = stem.strip().rstrip(".")
    return stem or "New Song"


def sanitize_id(value: str) -> str:
    """Return a PZ-safe ASCII identifier from a filename or display name.

    Strips the file extension, NFD-normalizes to remove diacritics,
    removes all non-alphanumeric characters, and truncates to 48 chars.

    Args:
        value: Filename or display string to convert.

    Returns:
        Up to 48-character alphanumeric ASCII string; "Track" if result is empty.
    """
    base = Path(value).stem
    base = unicodedata.normalize("NFD", base)
    base = "".join(ch for ch in base if unicodedata.category(ch) != "Mn")
    base = re.sub(r"[^A-Za-z0-9]", "", base)
    if not base:
        base = "Track"
    return base[:48]


def unique_sanitize_id(value: str, used_ids: set[str]) -> str:
    """Return a globally unique sanitized ID, appending a deterministic hash suffix on collision.

    Args:
        value: Filename or display string.
        used_ids: Mutable set of already-used IDs (updated in-place).

    Returns:
        Unique sanitized ID string (max 48 chars).
    """
    stem = Path(value).stem
    raw_base = unicodedata.normalize("NFD", stem)
    raw_base = "".join(ch for ch in raw_base if unicodedata.category(ch) != "Mn")
    raw_base = re.sub(r"[^A-Za-z0-9]", "", raw_base)
    base = sanitize_id(value)
    needs_suffix = (raw_base == "") or raw_base.isdigit()
    if (not needs_suffix) and base not in used_ids:
        used_ids.add(base)
        return base

    digest = hashlib.sha1(stem.encode("utf-8")).hexdigest().upper()[:6]
    max_base_len = max(1, 48 - 1 - len(digest))
    candidate = f"{base[:max_base_len]}_{digest}"
    if candidate not in used_ids:
        used_ids.add(candidate)
        return candidate

    n = 2
    while True:
        suffix = f"_{digest}{n}"
        max_base_len = max(1, 48 - len(suffix))
        candidate = f"{base[:max_base_len]}{suffix}"
        if candidate not in used_ids:
            used_ids.add(candidate)
            return candidate
        n += 1


def display_name_from_file(path: Path) -> str:
    """Return a human-readable display name from a file path (stem with _ replaced by space)."""
    return path.stem.replace("_", " ").strip()


def _pz_safe_display_text(value: str) -> str:
    """Strip characters that break PZ script string literals (double-quotes, backslash, pipe)."""
    return re.sub(r'["\\\|]', "", value)


def _safe_audio_output_name(track_key: str, side_b: bool = False) -> str:
    """Return the canonical OGG output filename for a track key.

    Args:
        track_key: The sanitized track identifier (no extension).
        side_b: If True, appends "_B" suffix for B-side audio.

    Returns:
        Filename string ending in ".ogg".
    """
    stem = re.sub(r"[^A-Za-z0-9_\-]", "_", track_key)
    if side_b:
        stem = f"{stem}_B"
    return f"{stem}.ogg"
