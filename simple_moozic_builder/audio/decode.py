"""Audio decode and resample helpers (soundfile / miniaudio spike backend).

Public API:
    _audio_backend_mode() -> str
    _soundfile_backend_ready() -> bool
    _audio_trace_enabled() -> bool
    _audio_trace(msg) -> None
    _resample_pcm16(data, src_rate, dst_rate) -> np.ndarray
    _decode_to_pcm16(source, target_rate, target_channels) -> tuple[np.ndarray, int]
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from ..core.paths import app_root

try:  # Optional spike dependency for lighter conversion/write path.
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore[assignment]

try:  # Optional spike dependency for direct OGG writing.
    import soundfile as sf  # type: ignore
except Exception:
    sf = None  # type: ignore[assignment]

try:  # Optional decoder used to normalise mixed input sources.
    import miniaudio  # type: ignore
except Exception:
    miniaudio = None  # type: ignore[assignment]


def _audio_backend_mode() -> str:
    """Return the configured audio backend mode: 'soundfile', 'ffmpeg', or 'auto'."""
    mode = (os.environ.get("SMB_AUDIO_BACKEND", "auto") or "auto").strip().lower()
    if mode in ("soundfile", "ffmpeg"):
        return mode
    return "auto"


def _soundfile_backend_ready() -> bool:
    """Return True when both soundfile and numpy are importable."""
    return sf is not None and np is not None


def _audio_trace_enabled() -> bool:
    """Return True when the SMB_TRACE_AUDIO environment variable is set to a truthy value."""
    return (os.environ.get("SMB_TRACE_AUDIO", "") or "").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def _audio_trace(msg: str) -> None:
    """Append a timestamped trace message to the audio trace log file when tracing is enabled."""
    if not _audio_trace_enabled():
        return
    try:
        p = app_root() / "simple_moozic_builder_audio_trace.log"
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with p.open("a", encoding="utf-8") as f:
            f.write(f"[{stamp}] {msg}\n")
    except Exception:
        pass


def _resample_pcm16(data: "np.ndarray", src_rate: int, dst_rate: int) -> "np.ndarray":
    """Linearly resample int16 PCM data from src_rate to dst_rate."""
    if src_rate == dst_rate:
        return data
    if data.size == 0:
        return data
    frames = data.shape[0]
    channels = data.shape[1]
    out_frames = max(1, int(round(frames * (dst_rate / src_rate))))
    x_old = np.linspace(0.0, 1.0, num=frames, endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=out_frames, endpoint=False)
    out = np.empty((out_frames, channels), dtype=np.float32)
    for c in range(channels):
        out[:, c] = np.interp(x_new, x_old, data[:, c].astype(np.float32))
    return np.clip(out, -32768, 32767).astype(np.int16)


def _decode_to_pcm16(
    source: Path,
    target_rate: int = 44100,
    target_channels: int = 2,
) -> "tuple[np.ndarray, int]":
    """Decode an audio file to interleaved int16 PCM at the requested rate and channel count.

    Tries soundfile first, falls back to miniaudio, raises SystemExit when no backend is available.
    """
    if np is None:
        raise SystemExit(
            "numpy is required for the soundfile conversion spike backend."
        )
    decode_err: Exception | None = None
    if sf is not None:
        try:
            data, sr = sf.read(str(source), dtype="int16", always_2d=True)
        except Exception as e:
            decode_err = e
            data = None
            sr = target_rate
    else:
        data = None
        sr = target_rate
    if data is None:
        if miniaudio is None:
            raise SystemExit(
                f"No decode backend available (soundfile failed: {decode_err}; miniaudio missing)."
            )
        decoded = miniaudio.decode_file(
            str(source),
            output_format=miniaudio.SampleFormat.SIGNED16,
            nchannels=target_channels,
            sample_rate=target_rate,
        )
        # Copy out of miniaudio-owned buffer so callers don't hold dangling memory.
        arr = np.frombuffer(decoded.samples, dtype=np.int16).copy()
        if target_channels > 1:
            arr = arr.reshape(-1, target_channels)
        else:
            arr = arr.reshape(-1, 1)
        return np.ascontiguousarray(arr), target_rate

    if data.shape[1] != target_channels:
        if data.shape[1] == 1 and target_channels == 2:
            data = np.repeat(data, 2, axis=1)
        elif data.shape[1] >= 2 and target_channels == 1:
            data = np.mean(data[:, :2], axis=1, keepdims=True).astype(np.int16)
        else:
            data = data[:, :target_channels]
            if data.shape[1] < target_channels:
                pad = np.zeros(
                    (data.shape[0], target_channels - data.shape[1]), dtype=np.int16
                )
                data = np.concatenate([data, pad], axis=1)
    if sr != target_rate:
        data = _resample_pcm16(data, sr, target_rate)
    return data.astype(np.int16), target_rate
