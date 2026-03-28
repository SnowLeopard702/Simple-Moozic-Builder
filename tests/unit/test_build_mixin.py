"""Unit tests for BuildPipelineMixin.

Tests exercise each method in isolation using a lightweight host stub — no Tk
display is required.
"""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch, call


# ---------------------------------------------------------------------------
# Minimal stub host
# ---------------------------------------------------------------------------


class _HostStub:
    """Lightweight host satisfying BuildPipelineMixin's declared dependencies."""

    def __init__(self):
        self.audio_dir_active = Path("/tmp/audio")
        self.track_rows: list[dict] = []
        self.track_settings: dict = {}
        self.status_var = MagicMock()
        self.preview_title_label = MagicMock()
        self.build_progress_var = MagicMock()
        self.progress_bar = MagicMock()
        self.progress_bar.cget.return_value = "determinate"
        self.preview_scroll = MagicMock()
        self.preview_scroll.winfo_children.return_value = []
        self.preview_images: list = []
        self.preview_tile_overflow = False
        self.final_output_dir = None
        self.completion_var = MagicMock()
        self.mod_id_var = MagicMock()
        self.mod_id_var.get.return_value = "TM_TestPack"
        self.parent_mod_var = MagicMock()
        self.parent_mod_var.get.return_value = "TrueMoozic"
        self.name_var = MagicMock()
        self.name_var.get.return_value = "Test Pack"
        self.author_var = MagicMock()
        self.author_var.get.return_value = "Tester"
        self.poster_path = None
        self.poster_add_name_var = MagicMock()
        self.poster_add_name_var.get.return_value = False
        self.assets_root = Path("/tmp/assets")
        self.out_dir = Path("/tmp/out")
        self.global_vinyl_mask_var = MagicMock()
        self.global_vinyl_mask_var.get.return_value = "inside"

        # Methods expected from app.py
        self._pick_active_audio_dir = MagicMock(return_value=Path("/tmp/audio"))
        self._redraw_tree = MagicMock()
        self.refresh_songs = MagicMock()
        self.update_idletasks = MagicMock()


def _bind(host: _HostStub, method_name: str):
    from simple_moozic_builder.ui.build_mixin import BuildPipelineMixin

    return getattr(BuildPipelineMixin, method_name).__get__(host, type(host))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestPreflight(unittest.TestCase):
    def setUp(self):
        self.host = _HostStub()
        self.fn = _bind(self.host, "_preflight")

    def test_returns_error_when_mod_id_empty(self):
        self.host.mod_id_var.get.return_value = "   "
        errors = self.fn()
        self.assertTrue(any("Mod ID" in e for e in errors))

    def test_returns_error_when_no_songs_selected(self):
        self.host.track_settings = {"song.ogg": {"cassette": False, "vinyl": False}}
        errors = self.fn()
        self.assertTrue(any("cassette or vinyl" in e for e in errors))

    def test_no_errors_when_valid(self):
        self.host.track_settings = {"song.ogg": {"cassette": True, "vinyl": False}}
        errors = self.fn()
        self.assertEqual(errors, [])

    def test_returns_error_for_missing_cover_file(self):
        self.host.track_settings = {
            "song.ogg": {"cassette": True, "cover": "/nonexistent/cover.png"}
        }
        errors = self.fn()
        self.assertTrue(any("Missing cover" in e for e in errors))


class TestComputeGenerationCounts(unittest.TestCase):
    def setUp(self):
        self.host = _HostStub()
        self.fn = _bind(self.host, "_compute_generation_counts")

    def test_counts_cassette_and_vinyl(self):
        self.host.track_rows = [
            {
                "ogg": Path("a.ogg"),
                "source": Path("a.mp3"),
                "status": "ok",
                "detail": "",
            },
            {
                "ogg": Path("b.ogg"),
                "source": Path("b.mp3"),
                "status": "ok",
                "detail": "",
            },
            {
                "ogg": Path("c.ogg"),
                "source": Path("c.mp3"),
                "status": "ok",
                "detail": "",
            },
        ]
        self.host.track_settings = {
            "a.ogg": {"cassette": True, "vinyl": False},
            "b.ogg": {"cassette": True, "vinyl": True},
            "c.ogg": {"cassette": False, "vinyl": True},
        }
        cassette, vinyl = self.fn()
        self.assertEqual(cassette, 2)
        self.assertEqual(vinyl, 2)

    def test_excludes_keys_not_in_track_rows(self):
        self.host.track_rows = [
            {
                "ogg": Path("a.ogg"),
                "source": Path("a.mp3"),
                "status": "ok",
                "detail": "",
            },
        ]
        self.host.track_settings = {
            "a.ogg": {"cassette": True, "vinyl": False},
            "orphan.ogg": {"cassette": True, "vinyl": True},
        }
        cassette, vinyl = self.fn()
        self.assertEqual(cassette, 1)
        self.assertEqual(vinyl, 0)

    def test_empty_settings_returns_zeros(self):
        self.host.track_rows = []
        self.host.track_settings = {}
        cassette, vinyl = self.fn()
        self.assertEqual(cassette, 0)
        self.assertEqual(vinyl, 0)


class TestBuildConfig(unittest.TestCase):
    def setUp(self):
        self.host = _HostStub()
        self.fn = _bind(self.host, "_build_config")

    def test_returns_dict_with_mod_id(self):
        self.host.track_rows = []
        cfg = self.fn()
        self.assertEqual(cfg["mod_id"], "TM_TestPack")

    def test_uses_mod_id_as_name_when_name_empty(self):
        self.host.name_var.get.return_value = "  "
        self.host.track_rows = []
        cfg = self.fn()
        self.assertEqual(cfg["name"], "TM_TestPack")

    def test_standalone_bundle_true_when_no_parent(self):
        self.host.parent_mod_var.get.return_value = ""
        self.host.track_rows = []
        cfg = self.fn()
        self.assertTrue(cfg["standalone_bundle"])

    def test_standalone_bundle_false_when_parent_set(self):
        self.host.parent_mod_var.get.return_value = "TrueMoozic"
        self.host.track_rows = []
        cfg = self.fn()
        self.assertFalse(cfg["standalone_bundle"])

    def test_track_modes_excludes_none_cfg(self):
        self.host.track_rows = [
            {
                "ogg": Path("a.ogg"),
                "source": Path("a.mp3"),
                "status": "ok",
                "detail": "",
            },
        ]
        self.host.track_settings = {}  # no cfg for a.ogg → should be excluded
        cfg = self.fn()
        self.assertNotIn("a.ogg", cfg["track_modes"])


class TestPickDefaultPreviewAsset(unittest.TestCase):
    def setUp(self):
        self.host = _HostStub()
        self.fn = _bind(self.host, "_pick_default_preview_asset")

    def test_returns_none_when_no_candidates(self):
        # assets_root points to /tmp/assets which won't have texture subdirs
        result = self.fn("vinyl", "Test Song")
        self.assertIsNone(result)

    def test_returns_none_for_unknown_mode(self):
        result = self.fn("unknown_mode", "Test Song")
        self.assertIsNone(result)


class TestConvertAudio(unittest.TestCase):
    def setUp(self):
        self.host = _HostStub()
        self.fn = _bind(self.host, "convert_audio")

    def test_returns_true_when_no_rows(self):
        self.host.track_rows = []
        result = self.fn()
        self.assertTrue(result)
        self.host.status_var.set.assert_called_with("No songs found to convert")

    def test_calls_refresh_songs_on_success(self):
        src = MagicMock()
        src.resolve.return_value = Path("/audio/track.mp3")
        ogg = MagicMock()
        ogg.name = "track.ogg"
        self.host.track_rows = [
            {"ogg": ogg, "source": src, "status": "ok", "detail": ""}
        ]
        mock_entry = MagicMock()
        mock_entry.source.resolve.return_value = Path("/audio/track.mp3")
        mock_entry.ogg = ogg
        mock_entry.status = "ok"
        mock_entry.detail = ""
        with patch(
            "simple_moozic_builder.ui.build_mixin.convert_single_audio_file",
            return_value=mock_entry,
        ):
            result = self.fn()
        self.assertTrue(result)
        self.host.refresh_songs.assert_called_once()

    def test_returns_false_on_system_exit(self):
        src = MagicMock()
        src.resolve.return_value = Path("/audio/track.mp3")
        ogg = MagicMock()
        ogg.name = "track.ogg"
        self.host.track_rows = [
            {"ogg": ogg, "source": src, "status": "ok", "detail": ""}
        ]
        with (
            patch(
                "simple_moozic_builder.ui.build_mixin.convert_single_audio_file",
                side_effect=SystemExit("ffmpeg missing"),
            ),
            patch("simple_moozic_builder.ui.build_mixin.messagebox"),
        ):
            result = self.fn()
        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
