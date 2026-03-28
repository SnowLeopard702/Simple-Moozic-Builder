"""Interactive CLI prompt helpers and argument parsers.

Provides small parsing utilities used both by the interactive CLI prompts
(where the user types answers) and by the build orchestrator (which receives
the same string values via config dicts or argparse Namespace attributes).

Public API:
    _parse_yes_no(value, default) -> bool
    _parse_vinyl_art_placement(value, default) -> str
    _is_image_file(path) -> bool
    _resolve_cover_choice(cover_dir, choice) -> Optional[Path]
    _prompt_path(prompt, default) -> Path
    _prompt_text(prompt, default, required) -> str
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional


def _is_image_file(path: Path) -> bool:
    """Return True if *path* is a supported image file."""
    return path.is_file() and path.suffix.lower() in (
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".bmp",
    )


def _resolve_cover_choice(cover_dir: Path, choice: str) -> Optional[Path]:
    """Find a cover image in *cover_dir* matching *choice* (case-insensitive name/stem)."""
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
    # Exact name (with extension), case-insensitive
    for p in images:
        if p.name.lower() == needle:
            return p
    # Stem match (without extension), case-insensitive
    for p in images:
        if p.stem.lower() == needle:
            return p
    return None


def _prompt_path(prompt: str, default: Optional[Path] = None) -> Path:
    """Prompt user for a path, returning *default* on empty input."""
    suffix = f" [{default}]" if default else ""
    while True:
        raw = input(f"{prompt}{suffix}: ").strip()
        if not raw and default is not None:
            return default
        if raw:
            return Path(raw)
        print("Value required.")


def _prompt_text(
    prompt: str, default: Optional[str] = None, required: bool = True
) -> str:
    """Prompt user for text, returning *default* on empty input."""
    suffix = f" [{default}]" if default else ""
    while True:
        raw = input(f"{prompt}{suffix}: ").strip()
        if not raw and default is not None:
            return default
        if raw:
            return raw
        if not required:
            return ""
        print("Value required.")


def _parse_yes_no(value: str, default: bool = True) -> bool:
    """Coerce a freeform yes/no string to bool.

    Accepts: y, yes, true, 1 (True); n, no, false, 0 (False).
    Empty string returns *default*.
    """
    raw = (value or "").strip().lower()
    if not raw:
        return default
    return raw in ("y", "yes", "true", "1")


def _parse_vinyl_art_placement(value: str, default: str = "inside") -> str:
    """Coerce a freeform placement string to 'inside' or 'outside'.

    Accepts: i, in, inside, center, inner → 'inside'
             o, out, outside, outer      → 'outside'
    Empty string returns *default*.
    """
    raw = (value or "").strip().lower()
    if not raw:
        return default
    if raw in ("i", "in", "inside", "center", "inner"):
        return "inside"
    if raw in ("o", "out", "outside", "outer"):
        return "outside"
    return default
