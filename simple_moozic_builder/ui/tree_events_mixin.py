"""Tree event handler mixin for SimpleMoozicBuilderUI.

Provides all treeview interaction handlers: click, double-click, right-click,
motion/hover, keyboard shortcuts, and inline song rename.

Expected ``self`` attributes (set by SimpleMoozicBuilderUI.__init__):
    - tree: ttk.Treeview — main track list treeview
    - track_rows: list[dict] — track row dicts with "ogg", "source", "status", "detail"
    - track_settings: dict — per-song settings keyed by ogg filename
    - selected_ogg_name: str | None — currently selected ogg name
    - inline_editor: tk.Entry | None — active inline rename editor
    - _hover_tip_window: tk.Toplevel | None — current hover tooltip window
    - _native_dialog_active: bool — guard against re-entrant native dialogs
    - global_vinyl_mask_var: tk.StringVar
    - filter_var: tk.StringVar
    - last_song_pick_dir: Path
    - last_image_pick_dir: Path
    - status_var: tk.StringVar
    Methods expected on self (from other mixins or app.py):
    - start_preview_for_row(row_id)  — from AudioPreviewMixin
    - stop_preview()  — from AudioPreviewMixin
    - _selected_keys(fallback_key)  — from app.py
    - _update_selection_status_hint()  — from app.py
    - _audio_file_dialog_initial_dir()  — from app.py
    - _image_file_dialog_initial_dir()  — from app.py
    - _redraw_tree()  — from app.py
    - remove_selected_songs()  — from app.py
    - clear_selected_posters()  — from app.py
    - clear_selected_b_sides()  — from app.py
    - convert_selected_songs()  — from app.py
    - open_selected_file_location(row_id)  — from app.py
    - after(ms, fn)  — from Tk
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


class TreeEventsMixin:
    """Mixin providing treeview interaction handlers.

    No ``__init__`` — all state must be initialised by the host class.
    """

    def _on_tree_ctrl_key(self, event):
        from .constants import KEYCODE_A

        if self._is_key(event, KEYCODE_A, "a"):  # type: ignore[attr-defined]
            return self.on_tree_select_all(event)
        return None

    def on_tree_select(self, _event=None) -> None:
        selected = self.tree.selection()  # type: ignore[attr-defined]
        if selected:
            self.selected_ogg_name = selected[0]  # type: ignore[attr-defined]
        self._update_selection_status_hint()  # type: ignore[attr-defined]

    def on_tree_click(self, event) -> str | None:
        region = self.tree.identify("region", event.x, event.y)  # type: ignore[attr-defined]
        if region != "cell":
            return None

        row_id = self.tree.identify_row(event.y)  # type: ignore[attr-defined]
        col_id = self.tree.identify_column(event.x)  # type: ignore[attr-defined]
        if not row_id:
            return None

        actions = {
            "#2": "preview",
            "#4": "cassette",
            "#5": "vinyl",
            "#6": "bside",
            "#7": "cover",
        }
        action = actions.get(col_id)
        if not action:
            return None

        if action == "preview":
            self.tree.selection_set(row_id)  # type: ignore[attr-defined]
            self.start_preview_for_row(row_id)  # type: ignore[attr-defined]
            return "break"

        selected_rows = self._selected_keys(row_id)  # type: ignore[attr-defined]
        self.tree.selection_set(selected_rows)  # type: ignore[attr-defined]
        cfg = self.track_settings.setdefault(row_id, {})  # type: ignore[attr-defined]

        if action in ("cassette", "vinyl"):
            new_value = not bool(cfg.get(action, True))
            for key in selected_rows:
                rcfg = self.track_settings.setdefault(key, {})  # type: ignore[attr-defined]
                rcfg[action] = new_value
                if action == "vinyl" and not new_value:
                    rcfg["vinyl_art_placement"] = self.global_vinyl_mask_var.get()  # type: ignore[attr-defined]
            self._redraw_tree()  # type: ignore[attr-defined]
            self._update_selection_status_hint()  # type: ignore[attr-defined]
            return "break"

        if action == "bside":
            row_keys = list(selected_rows)

            def _pick_bside():
                selected = filedialog.askopenfilename(
                    title="Select B-Side audio",
                    initialdir=str(self._audio_file_dialog_initial_dir()),  # type: ignore[attr-defined]
                    filetypes=[
                        ("Audio", "*.ogg *.mp3 *.wav *.flac *.m4a *.aac *.wma"),
                        ("All files", "*.*"),
                    ],
                    parent=self,  # type: ignore[arg-type]
                )
                if selected:
                    self.last_song_pick_dir = Path(selected).resolve().parent  # type: ignore[attr-defined]
                    for key in row_keys:
                        self.track_settings.setdefault(key, {})["b_side"] = str(  # type: ignore[attr-defined]
                            Path(selected)
                        )
                    self._redraw_tree()  # type: ignore[attr-defined]
                    self._update_selection_status_hint()  # type: ignore[attr-defined]

            self._defer_native_dialog(_pick_bside)
            return "break"

        if action == "cover":
            row_keys = list(selected_rows)

            def _pick_cover():
                selected = filedialog.askopenfilename(
                    title="Select song cover",
                    initialdir=str(self._image_file_dialog_initial_dir()),  # type: ignore[attr-defined]
                    filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.webp;*.bmp")],
                    parent=self,  # type: ignore[arg-type]
                )
                if selected:
                    self.last_image_pick_dir = Path(selected).resolve().parent  # type: ignore[attr-defined]
                    for key in row_keys:
                        self.track_settings.setdefault(key, {})["cover"] = str(  # type: ignore[attr-defined]
                            Path(selected)
                        )
                    self._redraw_tree()  # type: ignore[attr-defined]
                    self._update_selection_status_hint()  # type: ignore[attr-defined]

            self._defer_native_dialog(_pick_cover)
            return "break"

        return None

    def _defer_native_dialog(self, fn) -> None:
        # Native dialogs opened directly from Treeview click handlers can crash on some
        # Windows Tk states; defer one tick to exit the event callback first.
        if self._native_dialog_active:  # type: ignore[attr-defined]
            return

        def _run():
            if self._native_dialog_active:  # type: ignore[attr-defined]
                return
            self._native_dialog_active = True  # type: ignore[attr-defined]
            try:
                fn()
            finally:
                self._native_dialog_active = False  # type: ignore[attr-defined]

        self.after(1, _run)  # type: ignore[attr-defined]

    def on_tree_double_click(self, event) -> str | None:
        region = self.tree.identify("region", event.x, event.y)  # type: ignore[attr-defined]
        if region != "cell":
            return None
        row_id = self.tree.identify_row(event.y)  # type: ignore[attr-defined]
        col_id = self.tree.identify_column(event.x)  # type: ignore[attr-defined]
        if not row_id or col_id != "#1":
            return None
        self.begin_inline_song_rename(row_id)
        return "break"

    def begin_inline_song_rename(self, row_id: str) -> None:
        if self.inline_editor is not None:  # type: ignore[attr-defined]
            try:
                self.inline_editor.destroy()  # type: ignore[attr-defined]
            except Exception:
                pass
            self.inline_editor = None  # type: ignore[attr-defined]
        current_row = next(
            (r for r in self.track_rows if r["ogg"].name == row_id),
            None,  # type: ignore[attr-defined]
        )
        if not current_row:
            return
        cfg = self.track_settings.get(row_id, {})  # type: ignore[attr-defined]
        current_name = str(cfg.get("display_name") or current_row["source"].stem)
        bbox = self.tree.bbox(row_id, "#1")  # type: ignore[attr-defined]
        if not bbox:
            return
        x, y, w, h = bbox
        editor = tk.Entry(self.tree)  # type: ignore[attr-defined]
        editor.insert(0, current_name)
        editor.place(x=x, y=y, width=w, height=h)
        editor.focus_set()
        editor.select_range(0, "end")
        self.inline_editor = editor  # type: ignore[attr-defined]

        def _cancel(_event=None):
            if self.inline_editor is not None:  # type: ignore[attr-defined]
                try:
                    self.inline_editor.destroy()  # type: ignore[attr-defined]
                except Exception:
                    pass
                self.inline_editor = None  # type: ignore[attr-defined]
            return "break"

        def _commit_impl(editor_ref: tk.Entry, new_name: str):
            if self.inline_editor is not editor_ref:  # type: ignore[attr-defined]
                return "break"
            _cancel()
            if not new_name or new_name == current_name:
                return "break"
            try:
                cfg = self.track_settings.setdefault(row_id, {})  # type: ignore[attr-defined]
                cfg["display_name"] = new_name
                if self.filter_var.get().strip():  # type: ignore[attr-defined]
                    # Filtering can depend on display_name, so refresh when a filter is active.
                    self._redraw_tree()  # type: ignore[attr-defined]
                elif row_id in self.tree.get_children():  # type: ignore[attr-defined]
                    self.tree.set(row_id, "source", new_name)  # type: ignore[attr-defined]
                    self.tree.selection_set(row_id)  # type: ignore[attr-defined]
                self.status_var.set(f"Updated display name: {new_name}")  # type: ignore[attr-defined]
            except Exception as e:
                messagebox.showerror("Rename failed", str(e))
            return "break"

        def _commit(_event=None):
            if self.inline_editor is None:  # type: ignore[attr-defined]
                return "break"
            editor_ref = self.inline_editor  # type: ignore[attr-defined]
            try:
                new_name = editor_ref.get().strip()
            except Exception:
                return "break"
            return _commit_impl(editor_ref, new_name)

        def _commit_on_focus_out(_event=None):
            # Defer commit until after Tk finishes the focus transition. This avoids
            # tearing down/rebuilding widgets inside the FocusOut callback (IME/Tk crash risk).
            if self.inline_editor is None:  # type: ignore[attr-defined]
                return "break"
            editor_ref = self.inline_editor  # type: ignore[attr-defined]
            try:
                pending_name = editor_ref.get().strip()
            except Exception:
                return "break"

            def _deferred():
                try:
                    _commit_impl(editor_ref, pending_name)
                except Exception:
                    pass

            self.after(1, _deferred)  # type: ignore[attr-defined]
            return "break"

        editor.bind("<Return>", _commit)
        editor.bind("<Escape>", _cancel)
        editor.bind("<FocusOut>", _commit_on_focus_out)

    def on_tree_release(self, _event=None) -> None:
        self.stop_preview()  # type: ignore[attr-defined]
        self._update_selection_status_hint()  # type: ignore[attr-defined]

    def on_tree_motion(self, event) -> None:
        region = self.tree.identify("region", event.x, event.y)  # type: ignore[attr-defined]
        row_id = self.tree.identify_row(event.y)  # type: ignore[attr-defined]
        if region == "cell" and row_id and self.tree.identify_column(event.x) == "#2":  # type: ignore[attr-defined]
            self.tree.configure(cursor="hand2")  # type: ignore[attr-defined]
            self._show_hover_tip(event.x_root, event.y_root, "Click and Hold to play")
        else:
            self.tree.configure(cursor="")  # type: ignore[attr-defined]
            self._hide_hover_tip()

    def on_tree_leave(self, _event=None) -> None:
        self.tree.configure(cursor="")  # type: ignore[attr-defined]
        self._hide_hover_tip()

    def _show_hover_tip(self, x_root: int, y_root: int, text: str) -> None:
        if self._hover_tip_window is None:  # type: ignore[attr-defined]
            tw = tk.Toplevel(self)  # type: ignore[arg-type]
            tw.wm_overrideredirect(True)
            label = tk.Label(
                tw,
                text=text,
                justify=tk.LEFT,
                background="#1f242c",
                foreground="#f0f4ff",
                relief=tk.SOLID,
                borderwidth=1,
                padx=6,
                pady=4,
            )
            label.pack()
            self._hover_tip_window = tw  # type: ignore[attr-defined]
        self._hover_tip_window.wm_geometry(f"+{x_root + 12}+{y_root + 18}")  # type: ignore[attr-defined]

    def _hide_hover_tip(self) -> None:
        if self._hover_tip_window is not None:  # type: ignore[attr-defined]
            try:
                self._hover_tip_window.destroy()  # type: ignore[attr-defined]
            except Exception:
                pass
            self._hover_tip_window = None  # type: ignore[attr-defined]

    def on_tree_right_click(self, event) -> str | None:
        row_id = self.tree.identify_row(event.y)  # type: ignore[attr-defined]
        if row_id:
            if row_id not in self.tree.selection():  # type: ignore[attr-defined]
                self.tree.selection_set(row_id)  # type: ignore[attr-defined]
        selected = self._selected_keys(row_id)  # type: ignore[attr-defined]
        if not selected:
            return "break"
        menu = tk.Menu(self, tearoff=0)  # type: ignore[arg-type]
        menu.add_command(
            label="Rename", command=lambda: self.begin_inline_song_rename(selected[0])
        )
        menu.add_separator()
        menu.add_command(
            label="Open File Location",
            command=lambda: self.open_selected_file_location(row_id),  # type: ignore[attr-defined]
        )
        menu.add_command(label="Convert", command=self.convert_selected_songs)  # type: ignore[attr-defined]
        menu.add_command(label="Clear Poster", command=self.clear_selected_posters)  # type: ignore[attr-defined]
        menu.add_command(label="Clear B-Side", command=self.clear_selected_b_sides)  # type: ignore[attr-defined]
        menu.add_separator()
        menu.add_command(label="Remove", command=self.remove_selected_songs)  # type: ignore[attr-defined]
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
        return "break"

    def on_delete_key(self, _event=None) -> str:
        self.remove_selected_songs()  # type: ignore[attr-defined]
        return "break"

    def on_tree_select_all(self, _event=None) -> str:
        self.tree.selection_set(self.tree.get_children())  # type: ignore[attr-defined]
        self._update_selection_status_hint()  # type: ignore[attr-defined]
        return "break"
