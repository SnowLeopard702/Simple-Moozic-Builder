"""Lightweight audio preview handle backed by miniaudio.

Plays an audio file in a daemon thread and exposes a simple
terminate / kill / wait interface compatible with subprocess.Popen
so the rest of the UI can treat both backends uniformly.

Public API:
    _MiniAudioPreviewHandle(audio_path)
"""

from __future__ import annotations

import threading
import time
from pathlib import Path

try:
    import miniaudio  # type: ignore
except Exception:
    miniaudio = None  # type: ignore[assignment]


class _MiniAudioPreviewHandle:
    """Plays an audio file via miniaudio in a background daemon thread."""

    def __init__(self, audio_path: Path):
        self._audio_path = audio_path
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._device = None
        self._start()

    def _start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        if miniaudio is None:
            return
        try:
            stream = miniaudio.stream_file(str(self._audio_path))
            self._device = miniaudio.PlaybackDevice()
            self._device.start(stream)
            while not self._stop_event.is_set():
                time.sleep(0.05)
        except Exception:
            pass
        finally:
            dev = self._device
            self._device = None
            if dev is not None:
                try:
                    dev.close()
                except Exception:
                    pass

    def terminate(self) -> None:
        self._stop_event.set()

    def kill(self) -> None:
        self._stop_event.set()

    def wait(self, timeout: float | None = None) -> None:
        t = self._thread
        if t is None:
            return
        t.join(timeout=timeout)
