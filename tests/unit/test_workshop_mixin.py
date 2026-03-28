"""Unit tests for WorkshopOutputMixin (ui/workshop_mixin.py)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from simple_moozic_builder.ui.workshop_mixin import WorkshopOutputMixin


class _FakeUI(WorkshopOutputMixin):
    """Minimal host class with the attrs WorkshopOutputMixin expects."""

    def __init__(self):
        self.final_output_dir: Path | None = None
        self.out_dir = Path("/tmp/smb_out")
        self.status_var = MagicMock()
        self.status_var.set = MagicMock()
        self.workshop_dir_override: Path | None = None


# ------------------------------------------------------------------
# _detect_default_workshop_dir
# ------------------------------------------------------------------


class TestDetectDefaultWorkshopDir:
    def test_returns_none_when_no_zomboid_dir(self, tmp_path):
        ui = _FakeUI()
        # HOME doesn't contain Zomboid/Workshop
        with patch.dict(
            "os.environ", {"HOME": str(tmp_path), "XDG_DATA_HOME": str(tmp_path)}
        ):
            with patch("pathlib.Path.home", return_value=tmp_path):
                result = ui._detect_default_workshop_dir()
        assert result is None

    def test_returns_path_when_zomboid_workshop_exists(self, tmp_path):
        workshop = tmp_path / "Zomboid" / "Workshop"
        workshop.mkdir(parents=True)
        ui = _FakeUI()
        with patch("pathlib.Path.home", return_value=tmp_path):
            result = ui._detect_default_workshop_dir()
        assert result == workshop

    def test_returns_xdg_path_when_home_missing_but_xdg_present(self, tmp_path):
        xdg = tmp_path / "xdg"
        workshop = xdg / "Zomboid" / "Workshop"
        workshop.mkdir(parents=True)
        ui = _FakeUI()
        # Patch home to a dir with no Zomboid, but XDG_DATA_HOME points to xdg
        empty_home = tmp_path / "home"
        empty_home.mkdir()
        with patch("pathlib.Path.home", return_value=empty_home):
            with patch.dict("os.environ", {"XDG_DATA_HOME": str(xdg)}):
                result = ui._detect_default_workshop_dir()
        assert result == workshop


# ------------------------------------------------------------------
# _resolve_workshop_dir — override path
# ------------------------------------------------------------------


class TestResolveWorkshopDir:
    def test_returns_override_when_set_and_exists(self, tmp_path):
        ui = _FakeUI()
        override = tmp_path / "custom_workshop"
        override.mkdir()
        ui.workshop_dir_override = override
        result = ui._resolve_workshop_dir()
        assert result == override
