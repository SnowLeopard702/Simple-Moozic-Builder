"""Audio preview mixin for SimpleMoozicBuilderUI.

Provides methods for starting/stopping audio previews using either the
miniaudio or ffplay backend.

Expected ``self`` attributes (set by SimpleMoozicBuilderUI.__init__):
    - preview_backend: str  — "miniaudio" or "ffplay"
    - preview_ffplay: str | None  — path to ffplay binary, or None
    - preview_proc: object | None  — current preview handle (Popen or _MiniAudioPreviewHandle)
    - track_rows: list[dict]  — list of track row dicts with "ogg" and "source" keys
    - status_var: tk.StringVar  — status bar variable
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

try:
    import miniaudio  # type: ignore
except Exception:
    miniaudio = None

from .audio_preview import _MiniAudioPreviewHandle

if TYPE_CHECKING:
    pass


class AudioPreviewMixin:
    """Mixin providing audio preview playback (miniaudio / ffplay backends).

    No ``__init__`` — all state must be initialised by the host class.
    """

    def _start_audio_preview(self, audio_path: Path) -> object | None:
        if self.preview_backend == "miniaudio" and miniaudio is not None:  # type: ignore[attr-defined]
            return _MiniAudioPreviewHandle(audio_path)
        if self.preview_ffplay is None:  # type: ignore[attr-defined]
            return None
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        return subprocess.Popen(
            [
                self.preview_ffplay,  # type: ignore[attr-defined]
                "-nodisp",
                "-autoexit",
                "-loglevel",
                "quiet",
                str(audio_path),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )

    def _stop_audio_handle(self, handle: object | None, timeout: float = 0.4) -> None:
        if handle is None:
            return
        try:
            getattr(handle, "terminate")()
        except Exception:
            pass
        try:
            getattr(handle, "wait")(timeout=timeout)
        except Exception:
            try:
                getattr(handle, "kill")()
            except Exception:
                pass

    def _preview_unavailable_message(self) -> str:
        has_miniaudio = miniaudio is not None
        has_ffplay = self.preview_ffplay is not None  # type: ignore[attr-defined]
        if not has_miniaudio and not has_ffplay:
            return "Preview unavailable: miniaudio not bundled and ffplay not found"
        if self.preview_backend == "ffplay" and not has_ffplay:  # type: ignore[attr-defined]
            return "Preview unavailable: ffplay not found"
        if self.preview_backend == "miniaudio" and not has_miniaudio:  # type: ignore[attr-defined]
            return "Preview unavailable: miniaudio not bundled"
        if not has_miniaudio:
            return "Preview unavailable: miniaudio not bundled"
        if not has_ffplay:
            return "Preview unavailable: ffplay not found"
        return "Preview unavailable: no audio backend"

    def _active_preview_backend_name(self) -> str:
        if self.preview_backend == "miniaudio" and miniaudio is not None:  # type: ignore[attr-defined]
            return "miniaudio"
        if self.preview_backend == "ffplay":  # type: ignore[attr-defined]
            return "ffplay"
        return "none"

    def start_preview_for_row(self, row_id: str) -> None:
        if not row_id:
            return
        backend = self._active_preview_backend_name()
        if backend == "ffplay" and self.preview_ffplay is None:  # type: ignore[attr-defined]
            self.status_var.set(self._preview_unavailable_message())  # type: ignore[attr-defined]
            return
        row = next((r for r in self.track_rows if r["ogg"].name == row_id), None)  # type: ignore[attr-defined]
        if not row:
            return
        audio_path = row["ogg"] if row["ogg"].exists() else row["source"]
        if not audio_path.exists():
            self.status_var.set("Preview unavailable: file missing")  # type: ignore[attr-defined]
            return
        self.stop_preview()
        try:
            self.preview_proc = self._start_audio_preview(audio_path)  # type: ignore[attr-defined]
            if self.preview_proc is None:  # type: ignore[attr-defined]
                self.status_var.set(self._preview_unavailable_message())  # type: ignore[attr-defined]
                return
            if backend == "miniaudio" and self.preview_ffplay is None:  # type: ignore[attr-defined]
                self.status_var.set(f"Previewing: {row['source'].name}")  # type: ignore[attr-defined]
            else:
                self.status_var.set(f"Previewing ({backend}): {row['source'].name}")  # type: ignore[attr-defined]
        except Exception as e:
            self.preview_proc = None  # type: ignore[attr-defined]
            self.status_var.set(f"Preview failed: {e}")  # type: ignore[attr-defined]

    def stop_preview(self) -> None:
        self._stop_audio_handle(self.preview_proc, timeout=0.4)  # type: ignore[attr-defined]
        self.preview_proc = None  # type: ignore[attr-defined]
