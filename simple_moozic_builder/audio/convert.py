"""Audio conversion — single file, whole library, create-from-sources, and rename.

Public API:
    _convert_with_soundfile(source, target) -> None
    convert_audio_library(audio_dir, force, progress_cb) -> dict[str, int]
    convert_single_audio_file(source_file, audio_dir, force) -> AudioTrackEntry
    create_song_from_sources(song_name, source_files, audio_dir, overwrite_existing) -> Path
    rename_song_asset(ogg_name, new_title, audio_dir, overwrite_existing) -> str
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Callable, Optional

from ..core.constants import AudioTrackEntry
from ..core.sanitize import safe_song_stem
from ..core.paths import ensure
from .workspace import (
    audio_source_root,
    audio_cache_root,
    ensure_audio_workspace,
    _collect_audio_sources,
)
from .ffmpeg import _locate_ffmpeg
from .decode import (
    _audio_backend_mode,
    _soundfile_backend_ready,
    _decode_to_pcm16,
    sf,
)
from .mix import (
    _create_mix_with_soundfile,
    _write_mix_metadata,
)


def _convert_with_soundfile(source: Path, target: Path) -> None:
    """Convert source audio to OGG/Vorbis at 44100 Hz stereo using soundfile.

    Raises SystemExit when the soundfile backend is unavailable.
    """
    if not _soundfile_backend_ready():
        raise SystemExit("soundfile backend unavailable (requires soundfile + numpy).")

    from .decode import np  # type: ignore[attr-defined]

    pcm, sr = _decode_to_pcm16(source, target_rate=44100, target_channels=2)
    target.parent.mkdir(parents=True, exist_ok=True)
    with sf.SoundFile(
        str(target),
        mode="w",
        samplerate=sr,
        channels=2,
        format="OGG",
        subtype="VORBIS",
    ) as out_sf:
        if pcm.shape[0] == 0:
            return
        frame_step = 16384
        for i in range(0, pcm.shape[0], frame_step):
            chunk = np.ascontiguousarray(pcm[i : i + frame_step], dtype=np.int16)
            out_sf.buffer_write(chunk.tobytes(), dtype="int16")


def convert_audio_library(
    audio_dir: Path,
    force: bool = False,
    progress_cb: Optional[Callable[[AudioTrackEntry], None]] = None,
) -> dict[str, int]:
    """Convert all non-OGG audio sources in audio_dir to OGG, reporting progress via progress_cb.

    Returns a summary dict with keys: total, converted, copied, skipped, failed.
    """
    src_root, cache_root = ensure_audio_workspace(audio_dir)
    sources = _collect_audio_sources(src_root)
    backend_mode = _audio_backend_mode()
    prefer_soundfile = backend_mode != "ffmpeg"
    ffmpeg = _locate_ffmpeg()

    summary = {
        "total": len(sources),
        "converted": 0,
        "copied": 0,
        "skipped": 0,
        "failed": 0,
    }

    for src in sources:
        target = cache_root / f"{src.stem}.ogg"
        up_to_date = target.exists() and target.stat().st_mtime >= src.stat().st_mtime
        if not force and up_to_date:
            entry = AudioTrackEntry(
                source=src, ogg=target, status="ready", detail="up-to-date"
            )
            summary["skipped"] += 1
            if progress_cb:
                progress_cb(entry)
            continue

        if src.suffix.lower() == ".ogg":
            if src.resolve() != target.resolve():
                shutil.copy2(src, target)
            summary["copied"] += 1
            entry = AudioTrackEntry(
                source=src, ogg=target, status="ready", detail="copied"
            )
            if progress_cb:
                progress_cb(entry)
            continue

        converted = False
        detail = ""
        if prefer_soundfile and _soundfile_backend_ready():
            try:
                _convert_with_soundfile(src, target)
                converted = True
                detail = "converted (soundfile)"
            except Exception as e:
                if backend_mode == "soundfile":
                    raise SystemExit(f"soundfile conversion failed for {src.name}: {e}")

        if not converted:
            if not ffmpeg:
                if prefer_soundfile and not _soundfile_backend_ready():
                    raise SystemExit(
                        "soundfile backend unavailable (needs soundfile + numpy) and ffmpeg was not found. "
                        "Install dependencies or set SMB_AUDIO_BACKEND=ffmpeg with ffmpeg available."
                    )
                raise SystemExit(
                    "ffmpeg is required for non-OGG conversion but was not found in PATH. "
                    "Install ffmpeg and ensure `ffmpeg` is available in your terminal."
                )

            cmd = [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(src),
                "-vn",
                "-c:a",
                "libvorbis",
                "-q:a",
                "5",
                str(target),
            ]
            completed = subprocess.run(cmd, capture_output=True, text=True)
            if completed.returncode != 0:
                summary["failed"] += 1
                detail_err = (
                    completed.stderr or completed.stdout or "ffmpeg failed"
                ).strip()
                entry = AudioTrackEntry(
                    source=src, ogg=target, status="failed", detail=detail_err
                )
                if progress_cb:
                    progress_cb(entry)
                continue
            detail = "converted (ffmpeg)"

        summary["converted"] += 1
        entry = AudioTrackEntry(source=src, ogg=target, status="ready", detail=detail)
        if progress_cb:
            progress_cb(entry)

    return summary


def convert_single_audio_file(
    source_file: Path,
    audio_dir: Path,
    force: bool = True,
) -> AudioTrackEntry:
    """Convert a single audio file to OGG, placing the result in the cache root.

    Native .ogg sources are returned in-place without duplication.
    """
    src_root, cache_root = ensure_audio_workspace(Path(audio_dir).resolve())
    src = Path(source_file).resolve()
    if not src.exists() or not src.is_file():
        raise SystemExit(f"Source file not found: {src}")

    # Native .ogg sources should be used in place; avoid duplicating them into _ogg.
    if src.suffix.lower() == ".ogg":
        return AudioTrackEntry(source=src, ogg=src, status="ready", detail="source ogg")

    backend_mode = _audio_backend_mode()
    prefer_soundfile = backend_mode != "ffmpeg"
    ffmpeg = _locate_ffmpeg()
    target = cache_root / f"{src.stem}.ogg"
    up_to_date = target.exists() and target.stat().st_mtime >= src.stat().st_mtime
    if not force and up_to_date:
        return AudioTrackEntry(
            source=src, ogg=target, status="ready", detail="up-to-date"
        )

    if prefer_soundfile and _soundfile_backend_ready():
        try:
            _convert_with_soundfile(src, target)
            return AudioTrackEntry(
                source=src, ogg=target, status="ready", detail="converted (soundfile)"
            )
        except Exception as e:
            if backend_mode == "soundfile":
                raise SystemExit(f"soundfile conversion failed: {e}")

    if not ffmpeg:
        if prefer_soundfile and not _soundfile_backend_ready():
            raise SystemExit(
                "soundfile backend unavailable (needs soundfile + numpy) and ffmpeg was not found."
            )
        raise SystemExit("ffmpeg is required for non-OGG conversion but was not found.")

    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(src),
        "-vn",
        "-c:a",
        "libvorbis",
        "-q:a",
        "5",
        str(target),
    ]
    completed = subprocess.run(cmd, capture_output=True, text=True)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "ffmpeg failed").strip()
        raise SystemExit(f"ffmpeg conversion failed: {detail}")
    return AudioTrackEntry(
        source=src, ogg=target, status="ready", detail="converted (ffmpeg)"
    )


def create_song_from_sources(
    song_name: str,
    source_files: list[Path],
    audio_dir: Path,
    overwrite_existing: bool = False,
) -> Path:
    """Stitch source_files together into a new OGG named after song_name.

    Returns the path to the newly created OGG file in the source root.
    """
    if not source_files:
        raise SystemExit("No source files were provided to create the song.")
    backend_mode = _audio_backend_mode()
    prefer_soundfile = backend_mode != "ffmpeg"
    ffmpeg = _locate_ffmpeg()
    if backend_mode == "ffmpeg" and not ffmpeg:
        raise SystemExit("ffmpeg was not found; cannot create a stitched song.")

    resolved_sources: list[Path] = []
    for src in source_files:
        p = Path(src).resolve()
        if not p.exists() or not p.is_file():
            raise SystemExit(f"Source file not found: {p}")
        resolved_sources.append(p)

    src_root = ensure(audio_source_root(Path(audio_dir).resolve()))
    cache_root = ensure(audio_cache_root(Path(audio_dir).resolve()))

    out_stem = safe_song_stem(song_name)
    out_path = src_root / f"{out_stem}.ogg"
    if not overwrite_existing:
        n = 2
        while out_path.exists():
            out_path = src_root / f"{out_stem} ({n}).ogg"
            n += 1
    elif out_path.exists():
        out_path.unlink()

    created = False
    soundfile_ready = _soundfile_backend_ready()
    soundfile_err: Exception | None = None
    if prefer_soundfile and soundfile_ready:
        try:
            _create_mix_with_soundfile(resolved_sources, out_path)
            created = True
        except Exception as e:
            soundfile_err = e
            if backend_mode == "soundfile":
                raise SystemExit(f"soundfile failed creating song: {e}")
    elif backend_mode == "soundfile":
        raise SystemExit(
            "soundfile backend unavailable (needs soundfile + numpy); cannot create stitched song."
        )

    if not created:
        if not ffmpeg:
            if prefer_soundfile and not soundfile_ready:
                raise SystemExit(
                    "soundfile backend unavailable (needs soundfile + numpy) and ffmpeg was not found; "
                    "cannot create stitched song."
                )
            if soundfile_err is not None:
                raise SystemExit(
                    f"soundfile failed creating song: {soundfile_err}; ffmpeg fallback was not found."
                )
            raise SystemExit("ffmpeg was not found; cannot create a stitched song.")
        cmd: list[str] = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        for src in resolved_sources:
            cmd.extend(["-i", str(src)])
        concat_inputs = "".join(f"[{idx}:a]" for idx in range(len(resolved_sources)))
        filter_graph = f"{concat_inputs}concat=n={len(resolved_sources)}:v=0:a=1[outa]"
        cmd.extend(
            [
                "-filter_complex",
                filter_graph,
                "-map",
                "[outa]",
                "-vn",
                "-c:a",
                "libvorbis",
                "-q:a",
                "5",
                str(out_path),
            ]
        )
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "ffmpeg failed").strip()
            raise SystemExit(f"ffmpeg failed creating song: {err}")

    cache_out = cache_root / out_path.name
    try:
        shutil.copy2(out_path, cache_out)
    except Exception:
        pass
    _write_mix_metadata(out_path, resolved_sources)
    _write_mix_metadata(cache_out, resolved_sources)
    return out_path


def rename_song_asset(
    ogg_name: str,
    new_title: str,
    audio_dir: Path,
    overwrite_existing: bool = False,
) -> str:
    """Rename a song asset (OGG + source file) to a new sanitised title.

    Returns the new OGG filename (stem + .ogg).
    """
    if not ogg_name:
        raise SystemExit("Missing source song key.")
    new_stem = safe_song_stem(new_title)
    if not new_stem:
        raise SystemExit("Song name cannot be empty.")

    src_root, cache_root = ensure_audio_workspace(Path(audio_dir).resolve())
    old_ogg = cache_root / ogg_name
    old_stem = Path(ogg_name).stem

    src_candidates = sorted(
        [p for p in src_root.iterdir() if p.is_file() and p.stem == old_stem],
        key=lambda p: 0 if p.suffix.lower() == ".ogg" else 1,
    )
    source_file = src_candidates[0] if src_candidates else None

    def _next_free(path: Path) -> Path:
        if not path.exists():
            return path
        n = 2
        while True:
            candidate = path.with_name(f"{path.stem} ({n}){path.suffix}")
            if not candidate.exists():
                return candidate
            n += 1

    if source_file is not None:
        src_target = source_file.with_name(f"{new_stem}{source_file.suffix}")
        if source_file.resolve() != src_target.resolve():
            if src_target.exists():
                if overwrite_existing:
                    src_target.unlink()
                else:
                    src_target = _next_free(src_target)
        if source_file.resolve() != src_target.resolve():
            source_file.rename(src_target)
        source_file = src_target

    new_ogg_name = f"{new_stem}.ogg"
    ogg_target = cache_root / new_ogg_name
    if old_ogg.resolve() != ogg_target.resolve() and ogg_target.exists():
        if overwrite_existing:
            ogg_target.unlink()
        else:
            ogg_target = _next_free(ogg_target)
    if old_ogg.exists():
        if old_ogg.resolve() != ogg_target.resolve():
            old_ogg.rename(ogg_target)
    elif source_file is not None and source_file.suffix.lower() == ".ogg":
        if source_file.resolve() != ogg_target.resolve():
            shutil.copy2(source_file, ogg_target)
    elif source_file is not None:
        convert_single_audio_file(source_file, src_root, force=True)
        generated = cache_root / f"{source_file.stem}.ogg"
        if generated.exists() and generated.resolve() != ogg_target.resolve():
            generated.rename(ogg_target)
    else:
        raise SystemExit(f"Could not locate song asset for key: {ogg_name}")

    return ogg_target.name
