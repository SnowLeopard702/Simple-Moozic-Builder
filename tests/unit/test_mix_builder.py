"""Unit tests for MixBuilderPopup.

Tests exercise the logic methods in isolation using a lightweight stub for the
parent (SimpleMoozicBuilderUI) — no Tk display is required.

All methods that manipulate self._song_files, self._mix_snapshot, and
self._apply_mix_snapshot are tested without importing CTk or opening a window.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Importable subset — extract pure logic without constructing the popup
# ---------------------------------------------------------------------------

# We test the pure-logic methods by pulling them off the class directly and
# binding them to a stub that carries only the required attrs.


class _PopupStub:
    """Minimal stub that satisfies the pure-logic parts of MixBuilderPopup."""

    def __init__(self):
        self._song_files: list[Path] = []
        self._mix_last_save_path: Path | None = None
        self._song_name_var = MagicMock()
        self._song_name_var.get.return_value = "Test Mix"
        self._build_msg_var = MagicMock()
        self._progress = MagicMock()
        self._progress_wrap = MagicMock()
        self._progress_wrap.winfo_ismapped.return_value = False
        self._btn_ok = MagicMock()
        self._btn_cancel = MagicMock()
        self._pulse_active = False
        self._pulse_after_id = None
        self._phase_compiling = False
        self._build_in_progress = False
        self._popup_preview_proc = None

        # Parent app stub
        self._app = MagicMock()
        self._app._mix_state_file.return_value = Path("/tmp/test_mix_state.json")
        self._app._audio_file_dialog_initial_dir.return_value = Path("/tmp/audio")
        self._app._mix_saves_root.return_value = Path("/tmp/mixes")
        self._app._is_key = MagicMock(return_value=False)
        self._app.audio_dir_active = Path("/tmp/audio")
        self._app._aux_preview_procs = []
        self._app.preview_backend = "miniaudio"

        def _after(ms, fn):
            fn()

        self._app.after = _after
        self.after = _after

        # Redraw stub
        self._redraw_files = MagicMock()

        # Bind pure-logic mixin methods that call each other internally
        from simple_moozic_builder.ui.mix_builder import MixBuilderPopup

        self._mix_snapshot = MixBuilderPopup._mix_snapshot.__get__(self, type(self))
        self._apply_mix_snapshot = MixBuilderPopup._apply_mix_snapshot.__get__(
            self, type(self)
        )

    def destroy(self):
        pass


def _bind(stub: _PopupStub, method_name: str):
    from simple_moozic_builder.ui.mix_builder import MixBuilderPopup

    return getattr(MixBuilderPopup, method_name).__get__(stub, type(stub))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestMixSnapshot(unittest.TestCase):
    def setUp(self):
        self.stub = _PopupStub()
        self.fn = _bind(self.stub, "_mix_snapshot")

    def test_includes_name_and_files(self):
        self.stub._song_files = [Path("/audio/a.mp3"), Path("/audio/b.ogg")]
        snap = self.fn()
        self.assertEqual(snap["name"], "Test Mix")
        self.assertEqual(snap["files"], ["/audio/a.mp3", "/audio/b.ogg"])
        self.assertEqual(snap["schema_version"], 1)

    def test_empty_files(self):
        snap = self.fn()
        self.assertEqual(snap["files"], [])


class TestApplyMixSnapshot(unittest.TestCase):
    def setUp(self):
        self.stub = _PopupStub()
        self.fn = _bind(self.stub, "_apply_mix_snapshot")

    def test_returns_false_for_non_dict(self):
        self.assertFalse(self.fn("not a dict"))
        self.assertFalse(self.fn(None))

    def test_applies_name_from_snapshot(self):
        data = {"schema_version": 1, "name": "My Mix", "files": []}
        result = self.fn(data)
        self.assertTrue(result)
        self.stub._song_name_var.set.assert_called_with("My Mix")

    def test_only_loads_existing_files(self, tmp_path=None):
        import tempfile, os

        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as f:
            real_path = f.name
        try:
            data = {
                "schema_version": 1,
                "name": "Test",
                "files": [real_path, "/nonexistent/file.ogg"],
            }
            self.fn(data)
            self.assertEqual(len(self.stub._song_files), 1)
            self.assertEqual(str(self.stub._song_files[0]), real_path)
        finally:
            os.unlink(real_path)

    def test_clears_existing_files_before_loading(self):
        self.stub._song_files = [Path("/old/track.ogg")]
        data = {"schema_version": 1, "name": "New", "files": []}
        self.fn(data)
        self.assertEqual(self.stub._song_files, [])


class TestRemoveSelectedFiles(unittest.TestCase):
    def setUp(self):
        self.stub = _PopupStub()
        self.fn = _bind(self.stub, "_remove_selected_files")

    def test_removes_files_by_1indexed_selection(self):
        self.stub._song_files = [Path("a.ogg"), Path("b.ogg"), Path("c.ogg")]
        self.stub._files_tree = MagicMock()
        self.stub._files_tree.selection.return_value = ["2"]  # 1-indexed → index 1
        self.fn()
        self.assertEqual(self.stub._song_files, [Path("a.ogg"), Path("c.ogg")])

    def test_no_op_when_selection_empty(self):
        self.stub._song_files = [Path("a.ogg")]
        self.stub._files_tree = MagicMock()
        self.stub._files_tree.selection.return_value = []
        self.fn()
        self.assertEqual(len(self.stub._song_files), 1)


class TestMoveSelectedFiles(unittest.TestCase):
    def setUp(self):
        self.stub = _PopupStub()
        self.fn = _bind(self.stub, "_move_selected_files")

    def setUp_tree(self, selection):
        self.stub._files_tree = MagicMock()
        self.stub._files_tree.selection.return_value = selection
        self.stub._files_tree.selection_set = MagicMock()

    def test_move_up(self):
        self.stub._song_files = [Path("a.ogg"), Path("b.ogg"), Path("c.ogg")]
        self.setUp_tree(["2"])  # index 1 (b.ogg) → move to index 0
        self.fn(-1)
        self.assertEqual(self.stub._song_files[0].name, "b.ogg")
        self.assertEqual(self.stub._song_files[1].name, "a.ogg")

    def test_move_down(self):
        self.stub._song_files = [Path("a.ogg"), Path("b.ogg"), Path("c.ogg")]
        self.setUp_tree(["1"])  # index 0 (a.ogg) → move to index 1
        self.fn(1)
        self.assertEqual(self.stub._song_files[0].name, "b.ogg")
        self.assertEqual(self.stub._song_files[1].name, "a.ogg")

    def test_move_up_at_top_no_change(self):
        self.stub._song_files = [Path("a.ogg"), Path("b.ogg")]
        self.setUp_tree(["1"])  # already at index 0
        self.fn(-1)
        self.assertEqual(self.stub._song_files[0].name, "a.ogg")

    def test_no_op_when_empty_selection(self):
        self.stub._song_files = [Path("a.ogg"), Path("b.ogg")]
        self.setUp_tree([])
        self.fn(-1)
        self.assertEqual(self.stub._song_files[0].name, "a.ogg")


class TestClearFiles(unittest.TestCase):
    def test_clears_song_files(self):
        stub = _PopupStub()
        stub._song_files = [Path("a.ogg"), Path("b.ogg")]
        fn = _bind(stub, "_clear_files")
        fn()
        self.assertEqual(stub._song_files, [])
        stub._redraw_files.assert_called_once()


class TestSaveMixTo(unittest.TestCase):
    def test_saves_json_and_updates_last_save_path(self, tmp_path=None):
        import tempfile, os

        stub = _PopupStub()
        fn = _bind(stub, "_save_mix_to")
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "test.smbmix.json"
            result = fn(target)
        self.assertTrue(result)
        self.assertEqual(stub._mix_last_save_path, target)

    def test_returns_false_on_error(self):
        stub = _PopupStub()
        fn = _bind(stub, "_save_mix_to")
        # Try to save to an impossible path; also patch messagebox to avoid Tk requirement
        with patch("builtins.open", side_effect=PermissionError("denied")):
            with patch(
                "pathlib.Path.write_text", side_effect=PermissionError("denied")
            ):
                with patch("pathlib.Path.mkdir"):
                    with patch(
                        "simple_moozic_builder.ui.mix_builder.messagebox.showerror"
                    ):
                        result = fn(Path("/nonexistent_dir/x/y/z.json"))
        self.assertFalse(result)


class TestSaveLoadLastMixState(unittest.TestCase):
    def test_save_then_load_round_trip(self):
        import tempfile

        stub = _PopupStub()
        stub._song_files = []

        with tempfile.TemporaryDirectory() as td:
            state_file = Path(td) / "last_mix.json"
            stub._app._mix_state_file.return_value = state_file

            # Write state
            save_fn = _bind(stub, "_save_last_mix_state")
            save_fn()
            self.assertTrue(state_file.exists())

            # Load it back
            stub._song_name_var.get.return_value = ""
            load_fn = _bind(stub, "_load_last_mix_state")
            load_fn()
            # _apply_mix_snapshot was called (name set)
            stub._song_name_var.set.assert_called()

    def test_load_noop_when_file_missing(self):
        stub = _PopupStub()
        stub._app._mix_state_file.return_value = Path("/nonexistent/state.json")
        fn = _bind(stub, "_load_last_mix_state")
        fn()  # should not raise


if __name__ == "__main__":
    unittest.main()
