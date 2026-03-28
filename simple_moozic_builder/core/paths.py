"""Path helpers and runtime folder management.

Handles app root resolution (source-mode vs frozen PyInstaller),
directory creation, file operations, and default folder conventions.

Public API:
    app_root() -> Path
    bundled_resource_root() -> Path
    ensure(path) -> Path
    write(path, text) -> None
    copy_file_if_exists(src, dst) -> bool
    prune_empty_dirs(root) -> None
    bootstrap_runtime_folders(base_dir) -> dict[str, Path]
    default_assets_root() -> Path
    default_audio_root() -> Path
    default_output_root() -> Path
    default_cover_root() -> Path
    default_poster_root() -> Path
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Optional

from .constants import (
    AUDIO_FOLDER_NAME,
    AUDIO_CACHE_FOLDER_NAME,
    LEGACY_AUDIO_FOLDER_NAME,
    LEGACY_AUDIO_CACHE_FOLDER_NAME,
)


def app_root() -> Path:
    """Return the application root directory.

    In source mode returns the parent of this file.
    In a frozen PyInstaller build returns the directory containing the executable.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


def bundled_resource_root() -> Path:
    """Return the root directory where bundled assets live.

    In a frozen build this is sys._MEIPASS (or _internal/ on PyInstaller 6+).
    In source mode falls back to app_root().
    """
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass).resolve()
        internal = Path(sys.executable).resolve().parent / "_internal"
        if internal.exists():
            return internal
    return app_root()


def ensure(path: Path) -> Path:
    """Create directory (and parents) if it does not exist, then return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def write(path: Path, text: str) -> None:
    """Write UTF-8 text to path, creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _safe_console_print(*parts: object) -> None:
    """Print to stdout, gracefully handling Windows cp1252 console encoding."""
    text = " ".join(str(p) for p in parts)
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "backslashreplace").decode("ascii"))


def copy_file_if_exists(src: Path, dst: Path) -> bool:
    """Copy src to dst if src exists. Returns True on success, False if src missing."""
    if not src.exists() or not src.is_file():
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def prune_empty_dirs(root: Path) -> None:
    """Recursively remove all empty directories under root (bottom-up)."""
    if not root.exists():
        return
    for d in sorted(
        (p for p in root.rglob("*") if p.is_dir()),
        key=lambda p: len(p.parts),
        reverse=True,
    ):
        try:
            if not any(d.iterdir()):
                d.rmdir()
        except Exception:
            pass


def bootstrap_runtime_folders(base_dir: Optional[Path] = None) -> dict[str, Path]:
    """Create and return the standard runtime folder layout.

    Args:
        base_dir: Base directory; defaults to app_root().

    Returns:
        Dict with keys: root, audio, audio_cache, output.
    """
    root = (base_dir or app_root()).resolve()
    audio = ensure(root / AUDIO_FOLDER_NAME)
    legacy_audio = root / LEGACY_AUDIO_FOLDER_NAME
    if (not any(audio.iterdir())) and legacy_audio.exists() and legacy_audio.is_dir():
        audio = legacy_audio
    audio_cache = ensure(root / AUDIO_CACHE_FOLDER_NAME)
    legacy_cache = root / LEGACY_AUDIO_CACHE_FOLDER_NAME
    if (
        (not any(audio_cache.iterdir()))
        and legacy_cache.exists()
        and legacy_cache.is_dir()
    ):
        audio_cache = legacy_cache
    output = ensure(root / "OUTPUT")
    return {
        "root": root,
        "audio": audio,
        "audio_cache": audio_cache,
        "output": output,
    }


def default_assets_root() -> Path:
    """Return the default assets directory (bundled with the application)."""
    return bundled_resource_root() / "assets"


def default_audio_root() -> Path:
    """Return the default audio workspace directory next to the application."""
    root = app_root()
    preferred = root / AUDIO_FOLDER_NAME
    legacy = root / LEGACY_AUDIO_FOLDER_NAME
    legacy_cache = root / LEGACY_AUDIO_CACHE_FOLDER_NAME
    if legacy_cache.exists() and legacy_cache.is_dir() and not preferred.exists():
        return legacy_cache
    if legacy.exists() and legacy.is_dir() and not preferred.exists():
        return legacy
    return preferred


def default_output_root() -> Path:
    """Return the default output directory (OUTPUT/ next to the application)."""
    return app_root() / "OUTPUT"


def default_cover_root() -> Path:
    """Return the default starting directory for cover image file dialogs."""
    return Path.home()


def default_poster_root() -> Path:
    """Return the default poster/preview image directory inside assets."""
    return default_assets_root() / "poster"
