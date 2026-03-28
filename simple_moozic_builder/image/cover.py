"""Cover image helpers — file detection, variant pool validation, and cover choice resolution.

Public API:
    _is_image_file(path) -> bool
    _collect_numbered_variants(folder, prefix) -> list[int]
    _validate_contiguous_variant_pool(label, variants, expected_min, expected_max) -> None
    _resolve_cover_choice(cover_dir, choice) -> Optional[Path]
    _save_hr_cover(source, target, max_size) -> None
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PIL import Image

from .effects import _cover_letterbox


def _is_image_file(path: Path) -> bool:
    """Return True when path is an existing file with a recognised image extension."""
    return path.is_file() and path.suffix.lower() in (
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".bmp",
    )


def _collect_numbered_variants(folder: Path, prefix: str) -> list[int]:
    """Return sorted list of integer variant indices found in folder with the given prefix."""
    if not folder.exists():
        return []
    out: set[int] = set()
    for p in folder.iterdir():
        if not p.is_file() or not _is_image_file(p):
            continue
        stem = p.stem
        if not stem.startswith(prefix):
            continue
        suffix = stem[len(prefix) :]
        if suffix.isdigit():
            out.add(int(suffix))
    return sorted(out)


def _validate_contiguous_variant_pool(
    label: str,
    variants: list[int],
    expected_min: int,
    expected_max: int,
) -> None:
    """Raise SystemExit when variants does not exactly equal the range expected_min..expected_max."""
    expected = set(range(expected_min, expected_max + 1))
    found = set(variants)
    if found != expected:
        raise SystemExit(
            f"{label} must be exactly {expected_min}..{expected_max}. "
            f"Found: {sorted(found)}"
        )


def _resolve_cover_choice(cover_dir: Path, choice: str) -> Optional[Path]:
    """Resolve a user-supplied cover name (with or without extension) to a Path.

    Returns None when no match is found or choice is empty.
    Tries exact name match first, then stem-only match, both case-insensitive.
    """
    images = (
        [p for p in cover_dir.iterdir() if _is_image_file(p)]
        if cover_dir.exists()
        else []
    )
    if not images:
        return None

    if not choice.strip():
        return None

    needle = choice.strip().lower()

    # Exact name (with extension), case-insensitive.
    for p in images:
        if p.name.lower() == needle:
            return p

    # Stem match (without extension), case-insensitive.
    for p in images:
        if p.stem.lower() == needle:
            return p

    return None


def _save_hr_cover(source: Path, target: Path, max_size: int = 2048) -> None:
    """Letterbox-resize source to a square of at most max_size, saving to target as PNG."""
    with Image.open(source) as im:
        src = im.convert("RGBA")
        side = min(max_size, max(src.width, src.height))
        out = _cover_letterbox(src, side, side)
    target.parent.mkdir(parents=True, exist_ok=True)
    out.save(target, format="PNG")
