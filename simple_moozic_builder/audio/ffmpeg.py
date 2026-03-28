"""FFmpeg / ffplay binary location helpers.

Public API:
    _locate_ffmpeg() -> Optional[str]
    locate_ffplay() -> Optional[str]
    _candidate_binary_paths(binary_name) -> list[Path]
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from ..core.paths import app_root, bundled_resource_root


def _candidate_binary_paths(binary_name: str) -> list[Path]:
    """Return an ordered list of candidate paths to look for a bundled binary."""
    roots = []
    seen: set[str] = set()
    for root in (
        app_root(),
        bundled_resource_root(),
        app_root() / "_internal",
        bundled_resource_root() / "_internal",
    ):
        key = str(root.resolve()) if root.exists() else str(root)
        if key in seen:
            continue
        seen.add(key)
        roots.append(root)

    rel_dirs = (
        Path("."),
        Path("ffmpeg"),
        Path("bin"),
        Path("ffmpeg") / "bin",
    )
    out: list[Path] = []
    for root in roots:
        for rel in rel_dirs:
            out.append((root / rel / binary_name).resolve())
    return out


def _locate_ffmpeg() -> Optional[str]:
    """Return the path to the ffmpeg binary, or None if not found."""
    for p in _candidate_binary_paths("ffmpeg.exe"):
        if p.exists() and p.is_file():
            return str(p)
    return shutil.which("ffmpeg")


def locate_ffplay() -> Optional[str]:
    """Return the path to the ffplay binary, or None if not found.

    The 'ffmplay' typo fallback is intentional for compatibility with misnamed bundles.
    """
    for binary_name in ("ffplay.exe", "ffmplay.exe"):
        for p in _candidate_binary_paths(binary_name):
            if p.exists() and p.is_file():
                return str(p)
    return shutil.which("ffplay")
