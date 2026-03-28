"""Audio catalog — track discovery, status tracking, and OGG collection.

Public API:
    refresh_song_catalog(audio_dir) -> list[AudioTrackEntry]
    collect_available_oggs(audio_dir) -> list[Path]
    find_oggs(audio_dir) -> list[Path]
"""

from __future__ import annotations

from pathlib import Path

from ..core.constants import AudioTrackEntry
from .workspace import ensure_audio_workspace, audio_cache_root


def refresh_song_catalog(audio_dir: Path) -> list[AudioTrackEntry]:
    """Return a deduplicated, status-annotated list of audio tracks for audio_dir.

    Each entry records the source file, the target OGG path, and a status of
    'ready', 'stale', or 'needs convert'.
    """
    from .workspace import _collect_audio_sources  # avoid circular at module level

    src_root, cache_root = ensure_audio_workspace(audio_dir)
    raw_entries: list[AudioTrackEntry] = []

    sources = _collect_audio_sources(src_root)
    seen_oggs: set[Path] = set()

    for src in sources:
        target = cache_root / f"{src.stem}.ogg"
        src_is_ogg = src.suffix.lower() == ".ogg"
        seen_oggs.add(target.resolve())
        if not target.exists():
            if src_is_ogg:
                status = "ready"
                detail = "source ogg"
                target = src
                seen_oggs.add(src.resolve())
            else:
                status = "needs convert"
                detail = "not converted"
        else:
            src_mtime = src.stat().st_mtime
            dst_mtime = target.stat().st_mtime
            if dst_mtime >= src_mtime:
                status = "ready"
                detail = "up-to-date"
            else:
                status = "stale"
                detail = "source newer"
        raw_entries.append(
            AudioTrackEntry(source=src, ogg=target, status=status, detail=detail)
        )

    # Include cache-only OGGs (keeps CLI usable when users only drop OGG into Conversions).
    for ogg in sorted(
        [p for p in cache_root.iterdir() if p.is_file() and p.suffix.lower() == ".ogg"]
    ):
        resolved = ogg.resolve()
        if resolved in seen_oggs:
            continue
        raw_entries.append(
            AudioTrackEntry(source=ogg, ogg=ogg, status="ready", detail="cache-only")
        )

    # Canonicalize duplicate logical song keys that resolve to the same .ogg filename.
    # This can happen when users have same-stem files (e.g. song.mp3 + song.ogg).
    # Prefer source .ogg rows first, then better status.
    status_rank = {"ready": 3, "stale": 2, "needs convert": 1}
    deduped: dict[str, AudioTrackEntry] = {}
    for entry in raw_entries:
        key = entry.ogg.name
        keep = deduped.get(key)
        if keep is None:
            deduped[key] = entry
            continue
        entry_score = (
            1 if entry.source.suffix.lower() == ".ogg" else 0,
            status_rank.get(entry.status, 0),
            entry.source.stat().st_mtime if entry.source.exists() else 0.0,
        )
        keep_score = (
            1 if keep.source.suffix.lower() == ".ogg" else 0,
            status_rank.get(keep.status, 0),
            keep.source.stat().st_mtime if keep.source.exists() else 0.0,
        )
        if entry_score > keep_score:
            deduped[key] = entry

    return sorted(deduped.values(), key=lambda e: e.source.name.lower())


def collect_available_oggs(audio_dir: Path) -> list[Path]:
    """Return a sorted list of all available OGG paths in the audio workspace.

    Prefers converted cache entries; falls back to source-root OGG files.
    """
    src_root, cache_root = ensure_audio_workspace(audio_dir)
    by_name: dict[str, Path] = {}

    # Prefer converted cache when present.
    for p in sorted(
        [x for x in cache_root.iterdir() if x.is_file() and x.suffix.lower() == ".ogg"]
    ):
        by_name[p.name] = p

    # Fall back to source-root OGG files when no cache entry exists yet.
    for p in sorted(
        [x for x in src_root.iterdir() if x.is_file() and x.suffix.lower() == ".ogg"]
    ):
        if p.name not in by_name:
            by_name[p.name] = p

    return sorted(by_name.values(), key=lambda x: x.name.lower())


def find_oggs(audio_dir: Path) -> list[Path]:
    """Return a sorted list of OGG files from the audio workspace.

    Prefers the converted cache directory; falls back to legacy direct OGG files
    in audio_dir for backward compatibility.
    """
    cache = audio_cache_root(audio_dir)
    if cache.exists():
        cached = sorted(
            [p for p in cache.iterdir() if p.is_file() and p.suffix.lower() == ".ogg"]
        )
        if cached:
            return cached
    # Backward compatibility for legacy folders containing direct OGG files.
    if audio_dir.exists():
        return sorted(
            [
                p
                for p in audio_dir.iterdir()
                if p.is_file() and p.suffix.lower() == ".ogg"
            ]
        )
    return []
