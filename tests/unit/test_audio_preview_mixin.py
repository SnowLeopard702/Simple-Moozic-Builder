"""Unit tests for AudioPreviewMixin (ui/audio_preview_mixin.py)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from simple_moozic_builder.ui.audio_preview_mixin import AudioPreviewMixin


class _FakeUI(AudioPreviewMixin):
    """Minimal host class with the attrs AudioPreviewMixin expects."""

    def __init__(self, backend: str = "ffplay", ffplay: str | None = "/usr/bin/ffplay"):
        self.preview_backend = backend
        self.preview_ffplay = ffplay
        self.preview_proc = None
        self.track_rows: list[dict] = []
        self.status_var = MagicMock()
        self.status_var.get = MagicMock(return_value="")
        self.status_var.set = MagicMock()


# ------------------------------------------------------------------
# _preview_unavailable_message
# ------------------------------------------------------------------


class TestPreviewUnavailableMessage:
    def test_both_missing(self):
        ui = _FakeUI(backend="miniaudio", ffplay=None)
        with patch("simple_moozic_builder.ui.audio_preview_mixin.miniaudio", None):
            msg = ui._preview_unavailable_message()
        assert "miniaudio not bundled" in msg
        assert "ffplay not found" in msg

    def test_ffplay_backend_no_ffplay(self):
        ui = _FakeUI(backend="ffplay", ffplay=None)
        msg = ui._preview_unavailable_message()
        assert "ffplay not found" in msg

    def test_miniaudio_backend_no_miniaudio(self):
        ui = _FakeUI(backend="miniaudio", ffplay="/bin/ffplay")
        with patch("simple_moozic_builder.ui.audio_preview_mixin.miniaudio", None):
            msg = ui._preview_unavailable_message()
        assert "miniaudio not bundled" in msg

    def test_ffplay_missing_only(self):
        ui = _FakeUI(backend="ffplay", ffplay=None)
        with patch("simple_moozic_builder.ui.audio_preview_mixin.miniaudio", None):
            msg = ui._preview_unavailable_message()
        assert "ffplay not found" in msg

    def test_fallback_message(self):
        ui = _FakeUI(backend="unknown", ffplay=None)
        with patch("simple_moozic_builder.ui.audio_preview_mixin.miniaudio", None):
            msg = ui._preview_unavailable_message()
        # Should return some non-empty message
        assert "unavailable" in msg.lower() or "no audio" in msg.lower()


# ------------------------------------------------------------------
# _active_preview_backend_name
# ------------------------------------------------------------------


class TestActivePreviewBackendName:
    def test_returns_miniaudio_when_available(self):
        ui = _FakeUI(backend="miniaudio")
        fake_miniaudio = object()
        with patch(
            "simple_moozic_builder.ui.audio_preview_mixin.miniaudio", fake_miniaudio
        ):
            assert ui._active_preview_backend_name() == "miniaudio"

    def test_returns_ffplay_for_ffplay_backend(self):
        ui = _FakeUI(backend="ffplay")
        assert ui._active_preview_backend_name() == "ffplay"

    def test_returns_none_when_miniaudio_absent_and_backend_set(self):
        ui = _FakeUI(backend="miniaudio")
        with patch("simple_moozic_builder.ui.audio_preview_mixin.miniaudio", None):
            assert ui._active_preview_backend_name() == "none"


# ------------------------------------------------------------------
# stop_preview
# ------------------------------------------------------------------


class TestStopPreview:
    def test_stop_preview_clears_proc(self):
        ui = _FakeUI(backend="ffplay", ffplay="/bin/ffplay")
        mock_proc = MagicMock()
        ui.preview_proc = mock_proc
        ui.stop_preview()
        mock_proc.terminate.assert_called_once()
        assert ui.preview_proc is None

    def test_stop_preview_noop_when_none(self):
        ui = _FakeUI()
        ui.preview_proc = None
        # Should not raise
        ui.stop_preview()
        assert ui.preview_proc is None


# ------------------------------------------------------------------
# start_preview_for_row — no real audio files needed
# ------------------------------------------------------------------


class TestStartPreviewForRow:
    def test_empty_row_id_returns_early(self):
        ui = _FakeUI()
        ui.start_preview_for_row("")
        ui.status_var.set.assert_not_called()

    def test_missing_row_returns_early(self):
        ui = _FakeUI(backend="ffplay", ffplay="/bin/ffplay")
        ui.track_rows = []
        ui.start_preview_for_row("nonexistent.ogg")
        ui.status_var.set.assert_not_called()

    def test_ffplay_backend_no_ffplay_sets_unavailable(self):
        ui = _FakeUI(backend="ffplay", ffplay=None)
        # Row won't even be looked up — backend check fails first
        ui.start_preview_for_row("song.ogg")
        ui.status_var.set.assert_called_once()
        assert "unavailable" in ui.status_var.set.call_args[0][0].lower()
