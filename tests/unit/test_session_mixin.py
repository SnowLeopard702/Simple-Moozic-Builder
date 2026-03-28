"""Unit tests for SessionPersistenceMixin (ui/session_mixin.py)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from simple_moozic_builder.ui.session_mixin import SessionPersistenceMixin
from simple_moozic_builder.ui.constants import STATE_SCHEMA_VERSION


def _make_string_var(value: str = "") -> MagicMock:
    sv = MagicMock()
    sv.get = MagicMock(return_value=value)
    sv.set = MagicMock()
    return sv


def _make_bool_var(value: bool = False) -> MagicMock:
    bv = MagicMock()
    bv.get = MagicMock(return_value=value)
    bv.set = MagicMock()
    return bv


class _FakeUI(SessionPersistenceMixin):
    """Minimal host that satisfies SessionPersistenceMixin's self.* deps."""

    def __init__(self, tmp_path: Path):
        self._root = tmp_path
        self.mod_id_var = _make_string_var("TM_TestPack")
        self.parent_mod_var = _make_string_var("TrueMoozic")
        self.name_var = _make_string_var("Test Pack")
        self.author_var = _make_string_var("Tester")
        self.poster_path: Path | None = None
        self.poster_var = _make_string_var()
        self.poster_add_name_var = _make_bool_var(False)
        self.audio_dir_active = tmp_path
        self.audio_dir_override: Path | None = None
        self.audio_status_var = _make_string_var()
        self.last_song_pick_dir = Path.home()
        self.last_image_pick_dir = Path.home()
        self.out_dir = tmp_path / "out"
        self.out_dir.mkdir()
        self.workshop_dir_override: Path | None = None
        self.global_vinyl_mask_var = _make_string_var("inside")
        self.track_settings: dict = {}
        self.track_rows: list[dict] = []
        self.excluded_oggs: set[str] = set()
        self.filter_var = _make_string_var("")
        self.recent_projects: list[str] = []
        self.last_save_path: Path | None = None
        self.status_var = _make_string_var()

    # Stub methods called by session mixin that live in other parts of the host
    def _refresh_audio_source_button_text(self):
        pass

    def apply_global_vinyl_mask(self, mask: str):
        pass

    def _update_top_poster_preview(self, path):
        pass

    def refresh_songs(self):
        pass

    def _redraw_tree(self):
        pass

    def update_idletasks(self):
        pass

    # Override path helpers to use tmp_path
    def _saves_root(self) -> Path:
        root = self._root / "Saves"
        root.mkdir(parents=True, exist_ok=True)
        return root


# ------------------------------------------------------------------
# _project_snapshot
# ------------------------------------------------------------------


class TestProjectSnapshot:
    def test_returns_required_keys(self, tmp_path):
        ui = _FakeUI(tmp_path)
        snap = ui._project_snapshot()
        required = {
            "schema_version",
            "mod_id",
            "parent_mod_id",
            "name",
            "author",
            "poster_path",
            "add_name_to_poster",
            "ogg_output_dir",
            "last_song_pick_dir",
            "last_image_pick_dir",
            "output_dir",
            "workshop_dir",
            "global_vinyl_mask",
            "track_settings",
            "song_order",
            "excluded_oggs",
            "filter_text",
        }
        assert required.issubset(snap.keys())

    def test_schema_version(self, tmp_path):
        ui = _FakeUI(tmp_path)
        snap = ui._project_snapshot()
        assert snap["schema_version"] == STATE_SCHEMA_VERSION

    def test_mod_id_from_var(self, tmp_path):
        ui = _FakeUI(tmp_path)
        ui.mod_id_var.get.return_value = "TM_MyPack"
        snap = ui._project_snapshot()
        assert snap["mod_id"] == "TM_MyPack"

    def test_excluded_oggs_sorted(self, tmp_path):
        ui = _FakeUI(tmp_path)
        ui.excluded_oggs = {"b.ogg", "a.ogg", "c.ogg"}
        snap = ui._project_snapshot()
        assert snap["excluded_oggs"] == ["a.ogg", "b.ogg", "c.ogg"]


# ------------------------------------------------------------------
# _apply_snapshot round-trip
# ------------------------------------------------------------------


class TestApplySnapshot:
    def test_round_trip_mod_id(self, tmp_path):
        ui = _FakeUI(tmp_path)
        snap = {"mod_id": "TM_RoundTrip"}
        ui._apply_snapshot(snap)
        ui.mod_id_var.set.assert_called_once_with("TM_RoundTrip")

    def test_round_trip_excluded_oggs(self, tmp_path):
        ui = _FakeUI(tmp_path)
        snap = {"excluded_oggs": ["x.ogg", "y.ogg"]}
        ui._apply_snapshot(snap)
        assert ui.excluded_oggs == {"x.ogg", "y.ogg"}

    def test_filter_text_applied(self, tmp_path):
        ui = _FakeUI(tmp_path)
        snap = {"filter_text": "rock"}
        ui._apply_snapshot(snap)
        ui.filter_var.set.assert_called_once_with("rock")


# ------------------------------------------------------------------
# _recent_file / _state_file path helpers
# ------------------------------------------------------------------


class TestPathHelpers:
    def test_pack_saves_root_created(self, tmp_path):
        ui = _FakeUI(tmp_path)
        p = ui._pack_saves_root()
        assert p.exists() and p.is_dir()
        assert p.name == "packs"

    def test_mix_saves_root_created(self, tmp_path):
        ui = _FakeUI(tmp_path)
        p = ui._mix_saves_root()
        assert p.exists() and p.is_dir()
        assert p.name == "mixes"


# ------------------------------------------------------------------
# _write_project_file / _read_project_file
# ------------------------------------------------------------------


class TestProjectFileIO:
    def test_write_then_read_round_trips(self, tmp_path):
        ui = _FakeUI(tmp_path)
        target = tmp_path / "test.smbproj.json"
        result = ui._write_project_file(target)
        assert result is True
        assert target.exists()
        # Read it back
        data = json.loads(target.read_text())
        assert data["schema_version"] == STATE_SCHEMA_VERSION
