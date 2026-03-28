"""Mix metadata read/write and soundfile-based mixtape creation.

Public API:
    _mix_meta_path(ogg_path) -> Path
    _write_mix_metadata(ogg_path, source_files) -> None
    _read_mix_metadata(ogg_path) -> list[str]
    _copy_ogg_with_mix_meta(src_ogg, dst_ogg) -> None
    _create_mix_with_soundfile(source_files, out_path) -> None
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ..core.constants import MIX_META_SUFFIX
from ..core.sanitize import display_name_from_file
from .decode import (
    _audio_trace,
    _decode_to_pcm16,
    _soundfile_backend_ready,
    sf,
)


def _mix_meta_path(ogg_path: Path) -> Path:
    """Return the sidecar metadata path for an OGG file."""
    return ogg_path.with_suffix(MIX_META_SUFFIX)


def _write_mix_metadata(ogg_path: Path, source_files: list[Path]) -> None:
    """Write a JSON sidecar file listing the tracks that make up a mixtape OGG."""
    payload = {
        "type": "mixtape",
        "tracks": [
            display_name_from_file(p)
            for p in source_files
            if p.exists() and p.is_file()
        ],
    }
    try:
        _mix_meta_path(ogg_path).write_text(
            json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8"
        )
    except Exception:
        pass


def _read_mix_metadata(ogg_path: Path) -> list[str]:
    """Read and return the track list from a mixtape sidecar file; returns [] on failure."""
    meta_path = _mix_meta_path(ogg_path)
    if not meta_path.exists() or not meta_path.is_file():
        return []
    try:
        raw = json.loads(meta_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    tracks = raw.get("tracks") if isinstance(raw, dict) else None
    if not isinstance(tracks, list):
        return []
    return [str(t).strip() for t in tracks if str(t).strip()]


def _copy_ogg_with_mix_meta(src_ogg: Path, dst_ogg: Path) -> None:
    """Copy an OGG file together with its mix metadata sidecar if present."""
    shutil.copy2(src_ogg, dst_ogg)
    src_meta = _mix_meta_path(src_ogg)
    dst_meta = _mix_meta_path(dst_ogg)
    if src_meta.exists() and src_meta.is_file():
        try:
            shutil.copy2(src_meta, dst_meta)
        except Exception:
            pass


def _create_mix_with_soundfile(source_files: list[Path], out_path: Path) -> None:
    """Stitch source_files together into a single OGG at out_path using soundfile.

    Streams chunks into the encoder to avoid one huge write call that can crash.
    Raises SystemExit when the soundfile backend is unavailable.
    """
    if not _soundfile_backend_ready():
        raise SystemExit("soundfile backend unavailable (requires soundfile + numpy).")

    # Import numpy lazily via decode module to avoid hard dependency at module load.
    from .decode import np  # type: ignore[attr-defined]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with sf.SoundFile(
        str(out_path),
        mode="w",
        samplerate=44100,
        channels=2,
        format="OGG",
        subtype="VORBIS",
    ) as out_sf:
        _audio_trace(f"soundfile mix start: out={out_path} sources={len(source_files)}")
        for src in source_files:
            _audio_trace(f"decode start: {src}")
            pcm, _ = _decode_to_pcm16(src, target_rate=44100, target_channels=2)
            if pcm.shape[0] == 0:
                _audio_trace(f"skip empty: {src}")
                continue
            frame_step = 16384
            _audio_trace(f"write start: {src} frames={pcm.shape[0]}")
            for i in range(0, pcm.shape[0], frame_step):
                chunk = np.ascontiguousarray(pcm[i : i + frame_step], dtype=np.int16)
                out_sf.buffer_write(chunk.tobytes(), dtype="int16")
            _audio_trace(f"write done: {src}")
        _audio_trace(f"soundfile mix done: out={out_path}")
