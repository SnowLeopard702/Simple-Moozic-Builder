"""Audio workspace management — source/cache root resolution and source collection.

Public API:
    audio_source_root(audio_dir) -> Path
    audio_cache_root(audio_dir) -> Path
    ensure_audio_workspace(audio_dir) -> tuple[Path, Path]
    _collect_audio_sources(src_root) -> list[Path]
"""

from __future__ import annotations

from pathlib import Path

from ..core.constants import (
    AUDIO_CACHE_FOLDER_NAME,
    LEGACY_AUDIO_CACHE_FOLDER_NAME,
    AUDIO_SOURCE_EXTENSIONS,
)
from ..core.paths import ensure


def audio_source_root(audio_dir: Path) -> Path:
    """Return the source root for audio files.

    When audio_dir is itself a cache folder, it is used directly as the source root.
    Otherwise the directory itself is returned as the source root.
    """
    if audio_dir.name in (AUDIO_CACHE_FOLDER_NAME, LEGACY_AUDIO_CACHE_FOLDER_NAME):
        return audio_dir
    return audio_dir


def audio_cache_root(audio_dir: Path) -> Path:
    """Return the cache root for converted OGG files.

    When audio_dir is already a cache folder, return it directly.
    Prefers the canonical AUDIO_CACHE_FOLDER_NAME subfolder;
    falls back to the legacy subfolder when it already exists and the preferred one does not.
    """
    if audio_dir.name in (AUDIO_CACHE_FOLDER_NAME, LEGACY_AUDIO_CACHE_FOLDER_NAME):
        return audio_dir
    preferred = (
        audio_dir / AUDIO_CACHE_FOLDER_NAME if AUDIO_CACHE_FOLDER_NAME else audio_dir
    )
    legacy = (
        audio_dir / LEGACY_AUDIO_CACHE_FOLDER_NAME
        if LEGACY_AUDIO_CACHE_FOLDER_NAME
        else audio_dir
    )
    if legacy.exists() and legacy.is_dir() and not preferred.exists():
        return legacy
    return preferred


def ensure_audio_workspace(audio_dir: Path) -> tuple[Path, Path]:
    """Ensure source and cache directories exist, returning both paths."""
    src_root = ensure(audio_source_root(audio_dir))
    cache_root = ensure(audio_cache_root(audio_dir))
    return src_root, cache_root


def _collect_audio_sources(src_root: Path) -> list[Path]:
    """Return sorted list of audio source files in src_root with recognised extensions."""
    if not src_root.exists():
        return []
    return sorted(
        [
            p
            for p in src_root.iterdir()
            if p.is_file() and p.suffix.lower() in AUDIO_SOURCE_EXTENSIONS
        ]
    )
