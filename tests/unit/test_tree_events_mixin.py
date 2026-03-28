"""Unit tests for TreeEventsMixin.

Tests exercise each method in isolation using a lightweight host stub that
supplies the expected ``self.*`` attributes and method dependencies listed in
the mixin's module docstring — no Tk/CTk display is required.
"""

from __future__ import annotations

import tkinter as tk
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch, call


# ---------------------------------------------------------------------------
# Minimal stub host that satisfies TreeEventsMixin's declared dependencies
# ---------------------------------------------------------------------------


class _TreeStub:
    """Minimal stand-in for a ttk.Treeview."""

    def __init__(self):
        self._selection: list[str] = []
        self._children: list[str] = ["song1.ogg", "song2.ogg", "song3.ogg"]
        self._data: dict[str, dict] = {}
        self.cursor = ""

    def selection(self):
        return list(self._selection)

    def selection_set(self, rows):
        if isinstance(rows, (list, tuple)):
            self._selection = list(rows)
        else:
            self._selection = [rows]

    def identify(self, what, x, y):
        return "cell"

    def identify_row(self, y):
        return "song1.ogg"

    def identify_column(self, x):
        return "#1"

    def bbox(self, row_id, col):
        return (0, 0, 100, 20)

    def get_children(self):
        return list(self._children)

    def configure(self, **kw):
        if "cursor" in kw:
            self.cursor = kw["cursor"]

    def set(self, row_id, col, value):
        self._data.setdefault(row_id, {})[col] = value


class _HostStub:
    """Lightweight host satisfying all attributes listed in TreeEventsMixin docstring."""

    def __init__(self):
        self.tree = _TreeStub()
        self.track_rows = [
            {
                "ogg": Path("song1.ogg"),
                "source": Path("Song One.mp3"),
                "status": "ok",
                "detail": "",
            },
            {
                "ogg": Path("song2.ogg"),
                "source": Path("Song Two.mp3"),
                "status": "ok",
                "detail": "",
            },
        ]
        self.track_settings: dict = {}
        self.selected_ogg_name: str | None = None
        self.inline_editor: tk.Entry | None = None
        self._hover_tip_window = None
        self._native_dialog_active = False
        self.global_vinyl_mask_var = MagicMock()
        self.global_vinyl_mask_var.get.return_value = "inside"
        self.filter_var = MagicMock()
        self.filter_var.get.return_value = ""
        self.last_song_pick_dir = Path("/tmp")
        self.last_image_pick_dir = Path("/tmp")
        self.status_var = MagicMock()

        # Methods expected from other mixins / app.py
        self.start_preview_for_row = MagicMock()
        self.stop_preview = MagicMock()
        self._selected_keys = MagicMock(return_value=["song1.ogg"])
        self._update_selection_status_hint = MagicMock()
        self._audio_file_dialog_initial_dir = MagicMock(return_value=Path("/tmp/audio"))
        self._image_file_dialog_initial_dir = MagicMock(
            return_value=Path("/tmp/images")
        )
        self._redraw_tree = MagicMock()
        self.remove_selected_songs = MagicMock()
        self.clear_selected_posters = MagicMock()
        self.clear_selected_b_sides = MagicMock()
        self.convert_selected_songs = MagicMock()
        self.open_selected_file_location = MagicMock()
        self._is_key = MagicMock(return_value=False)

        # Tk-level
        self._after_calls: list = []

        def _after(ms, fn):
            fn()

        self.after = _after

        # Bind mixin methods that are called internally by other mixin methods
        from simple_moozic_builder.ui.tree_events_mixin import TreeEventsMixin

        self._show_hover_tip = TreeEventsMixin._show_hover_tip.__get__(self, type(self))
        self._hide_hover_tip = TreeEventsMixin._hide_hover_tip.__get__(self, type(self))

    def _get_method(self, name):
        """Retrieve a bound mixin method on this host."""
        from simple_moozic_builder.ui.tree_events_mixin import TreeEventsMixin

        return getattr(TreeEventsMixin, name).__get__(self, type(self))


# ---------------------------------------------------------------------------
# Helper to create a bound mixin method on a stub
# ---------------------------------------------------------------------------


def _bind(host: _HostStub, method_name: str):
    from simple_moozic_builder.ui.tree_events_mixin import TreeEventsMixin

    return getattr(TreeEventsMixin, method_name).__get__(host, type(host))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestOnTreeSelect(unittest.TestCase):
    def setUp(self):
        self.host = _HostStub()
        self.fn = _bind(self.host, "on_tree_select")

    def test_sets_selected_ogg_name_when_selection_exists(self):
        self.host.tree._selection = ["song2.ogg"]
        self.fn()
        self.assertEqual(self.host.selected_ogg_name, "song2.ogg")

    def test_does_not_change_selection_when_empty(self):
        self.host.selected_ogg_name = "song1.ogg"
        self.host.tree._selection = []
        self.fn()
        self.assertEqual(self.host.selected_ogg_name, "song1.ogg")

    def test_calls_update_hint(self):
        self.fn()
        self.host._update_selection_status_hint.assert_called_once()


class TestOnTreeRelease(unittest.TestCase):
    def setUp(self):
        self.host = _HostStub()
        self.fn = _bind(self.host, "on_tree_release")

    def test_stops_preview_and_updates_hint(self):
        self.fn()
        self.host.stop_preview.assert_called_once()
        self.host._update_selection_status_hint.assert_called_once()


class TestOnDeleteKey(unittest.TestCase):
    def test_calls_remove_and_returns_break(self):
        host = _HostStub()
        fn = _bind(host, "on_delete_key")
        result = fn()
        host.remove_selected_songs.assert_called_once()
        self.assertEqual(result, "break")


class TestOnTreeSelectAll(unittest.TestCase):
    def test_selects_all_children_and_returns_break(self):
        host = _HostStub()
        fn = _bind(host, "on_tree_select_all")
        result = fn()
        self.assertEqual(host.tree._selection, ["song1.ogg", "song2.ogg", "song3.ogg"])
        host._update_selection_status_hint.assert_called_once()
        self.assertEqual(result, "break")


class TestOnTreeClick(unittest.TestCase):
    def setUp(self):
        self.host = _HostStub()
        self.fn = _bind(self.host, "on_tree_click")

    def _make_event(self, x=0, y=0):
        ev = types.SimpleNamespace(x=x, y=y)
        return ev

    def test_returns_none_for_non_cell_region(self):
        self.host.tree.identify = lambda what, x, y: "heading"
        ev = self._make_event()
        result = self.fn(ev)
        self.assertIsNone(result)

    def test_returns_none_for_unknown_column(self):
        self.host.tree.identify_column = lambda x: "#3"
        ev = self._make_event()
        result = self.fn(ev)
        self.assertIsNone(result)

    def test_preview_column_triggers_start_preview(self):
        self.host.tree.identify_column = lambda x: "#2"
        self.host.tree.identify_row = lambda y: "song1.ogg"
        ev = self._make_event()
        result = self.fn(ev)
        self.host.start_preview_for_row.assert_called_once_with("song1.ogg")
        self.assertEqual(result, "break")

    def test_cassette_toggle(self):
        self.host.tree.identify_column = lambda x: "#4"
        self.host.tree.identify_row = lambda y: "song1.ogg"
        self.host._selected_keys.return_value = ["song1.ogg"]
        ev = self._make_event()
        result = self.fn(ev)
        self.assertEqual(result, "break")
        # cassette should now be False (toggled from default True)
        self.assertFalse(self.host.track_settings["song1.ogg"]["cassette"])

    def test_vinyl_toggle(self):
        self.host.tree.identify_column = lambda x: "#5"
        self.host.tree.identify_row = lambda y: "song1.ogg"
        self.host._selected_keys.return_value = ["song1.ogg"]
        ev = self._make_event()
        result = self.fn(ev)
        self.assertEqual(result, "break")
        self.assertFalse(self.host.track_settings["song1.ogg"]["vinyl"])


class TestDeferNativeDialog(unittest.TestCase):
    def test_calls_fn_via_after(self):
        host = _HostStub()
        fn = _bind(host, "_defer_native_dialog")
        callback = MagicMock()
        fn(callback)
        callback.assert_called_once()

    def test_skips_fn_when_already_active(self):
        host = _HostStub()
        host._native_dialog_active = True
        fn = _bind(host, "_defer_native_dialog")
        callback = MagicMock()
        fn(callback)
        callback.assert_not_called()


class TestHoverTip(unittest.TestCase):
    def test_show_creates_window_attr(self):
        host = _HostStub()
        # _show_hover_tip needs a Toplevel — mock it
        with patch(
            "simple_moozic_builder.ui.tree_events_mixin.tk.Toplevel"
        ) as MockToplevel:
            mock_tw = MagicMock()
            MockToplevel.return_value = mock_tw
            fn = _bind(host, "_show_hover_tip")
            fn(100, 200, "hello")
            self.assertEqual(host._hover_tip_window, mock_tw)

    def test_hide_clears_window_attr(self):
        host = _HostStub()
        mock_tw = MagicMock()
        host._hover_tip_window = mock_tw
        fn = _bind(host, "_hide_hover_tip")
        fn()
        mock_tw.destroy.assert_called_once()
        self.assertIsNone(host._hover_tip_window)

    def test_hide_is_noop_when_no_window(self):
        host = _HostStub()
        fn = _bind(host, "_hide_hover_tip")
        fn()  # should not raise


class TestOnTreeMotion(unittest.TestCase):
    def test_sets_hand_cursor_on_preview_column(self):
        host = _HostStub()
        host.tree.identify = lambda what, x, y: "cell"
        host.tree.identify_row = lambda y: "song1.ogg"
        host.tree.identify_column = lambda x: "#2"
        with patch("simple_moozic_builder.ui.tree_events_mixin.tk.Toplevel"):
            fn = _bind(host, "on_tree_motion")
            ev = types.SimpleNamespace(x=0, y=0, x_root=0, y_root=0)
            fn(ev)
        self.assertEqual(host.tree.cursor, "hand2")

    def test_clears_cursor_on_other_column(self):
        host = _HostStub()
        host.tree.identify = lambda what, x, y: "cell"
        host.tree.identify_row = lambda y: "song1.ogg"
        host.tree.identify_column = lambda x: "#1"
        mock_tw = MagicMock()
        host._hover_tip_window = mock_tw
        fn = _bind(host, "on_tree_motion")
        ev = types.SimpleNamespace(x=0, y=0, x_root=0, y_root=0)
        fn(ev)
        self.assertEqual(host.tree.cursor, "")


class TestOnTreeLeave(unittest.TestCase):
    def test_clears_cursor_and_hides_tip(self):
        host = _HostStub()
        mock_tw = MagicMock()
        host._hover_tip_window = mock_tw
        fn = _bind(host, "on_tree_leave")
        fn()
        self.assertEqual(host.tree.cursor, "")
        mock_tw.destroy.assert_called_once()
        self.assertIsNone(host._hover_tip_window)


class TestOnTreeDoubleClick(unittest.TestCase):
    def test_returns_none_for_non_cell(self):
        host = _HostStub()
        host.tree.identify = lambda what, x, y: "heading"
        fn = _bind(host, "on_tree_double_click")
        ev = types.SimpleNamespace(x=0, y=0)
        self.assertIsNone(fn(ev))

    def test_returns_none_for_non_name_column(self):
        host = _HostStub()
        host.tree.identify_column = lambda x: "#2"
        fn = _bind(host, "on_tree_double_click")
        ev = types.SimpleNamespace(x=0, y=0)
        self.assertIsNone(fn(ev))

    def test_initiates_rename_on_name_column(self):
        host = _HostStub()
        host.tree.identify_column = lambda x: "#1"
        begin_mock = MagicMock()
        host.begin_inline_song_rename = begin_mock
        fn = _bind(host, "on_tree_double_click")
        ev = types.SimpleNamespace(x=0, y=0)
        result = fn(ev)
        begin_mock.assert_called_once_with("song1.ogg")
        self.assertEqual(result, "break")


class TestOnTreeCtrlKey(unittest.TestCase):
    def test_ctrl_a_delegates_to_select_all(self):
        host = _HostStub()
        host._is_key = MagicMock(return_value=True)
        select_all_mock = MagicMock(return_value="break")
        host.on_tree_select_all = select_all_mock
        fn = _bind(host, "_on_tree_ctrl_key")
        ev = types.SimpleNamespace(keycode=65, char="a")
        result = fn(ev)
        select_all_mock.assert_called_once_with(ev)
        self.assertEqual(result, "break")

    def test_other_key_returns_none(self):
        host = _HostStub()
        host._is_key = MagicMock(return_value=False)
        fn = _bind(host, "_on_tree_ctrl_key")
        ev = types.SimpleNamespace(keycode=83, char="s")
        result = fn(ev)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
