"""Mix Builder popup for Simple Moozic Builder.

Provides ``MixBuilderPopup``, a ``ctk.CTkToplevel`` subclass that
encapsulates the Mix Builder dialog (song-list editor + mix creation).

The popup accesses parent state via ``self._app`` (a
``SimpleMoozicBuilderUI`` instance) for audio preview, directory helpers,
and post-build callbacks.
"""

from __future__ import annotations

import json
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import TYPE_CHECKING

try:
    import customtkinter as ctk
except Exception:  # pragma: no cover
    ctk = None  # type: ignore[assignment]

from ..audio.workspace import audio_cache_root
from ..audio.convert import create_song_from_sources
from ..core.sanitize import safe_song_stem as _safe_song_stem
from .crash_log import _write_crash_log
from .tooltip import Tooltip
from .constants import KEYCODE_A

if TYPE_CHECKING:
    pass


class MixBuilderPopup(ctk.CTkToplevel):
    """Modal Mix Builder dialog.

    Parameters
    ----------
    parent:
        The host ``SimpleMoozicBuilderUI`` instance.  Popup accesses
        parent state via ``self._app``.
    """

    def __init__(self, parent) -> None:  # parent: SimpleMoozicBuilderUI
        super().__init__(parent)
        self._app = parent
        self.title("Mix Builder")
        self.minsize(620, 480)

        self._place_normal_state()
        self.transient(parent)
        self.grab_set()
        self.focus_set()
        self._app._apply_window_icon(self)

        # Internal state
        self._mix_last_save_path: Path | None = None
        self._song_files: list[Path] = []
        self._popup_preview_proc: object | None = None
        self._build_in_progress = False
        self._pulse_active = False
        self._pulse_after_id: str | None = None
        self._phase_compiling = False

        self._build_ui()
        self._load_last_mix_state()

    # ------------------------------------------------------------------
    # Layout helpers
    # ------------------------------------------------------------------

    def _place_normal_state(self) -> None:
        width, height = 760, 620
        try:
            self.update_idletasks()
            self._app.update_idletasks()
            parent_w = max(width, int(self._app.winfo_width()))
            parent_h = max(height, int(self._app.winfo_height()))
            x = int(self._app.winfo_rootx() + (parent_w - width) / 2)
            y = int(self._app.winfo_rooty() + (parent_h - height) / 2)
            self.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            self.geometry("760x620")
        try:
            self.attributes("-fullscreen", False)
        except Exception:
            pass
        try:
            self.state("normal")
        except Exception:
            pass

    def _build_ui(self) -> None:
        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=16, pady=16)

        # Song name row
        row_name = ctk.CTkFrame(frame, fg_color="transparent")
        row_name.pack(fill="x", padx=8, pady=(8, 10))
        ctk.CTkLabel(row_name, text="Song Name", width=120, anchor="w").pack(
            side="left"
        )
        self._song_name_var = tk.StringVar(value="New Song")
        ctk.CTkEntry(row_name, textvariable=self._song_name_var).pack(
            side="left", fill="x", expand=True, padx=(6, 0)
        )

        ctk.CTkLabel(frame, text="Source Files").pack(anchor="w", padx=8)

        # Files treeview
        table_wrap = ctk.CTkFrame(frame, fg_color="transparent")
        table_wrap.pack(fill="both", expand=True, padx=8, pady=(4, 10))

        self._files_tree = ttk.Treeview(
            table_wrap,
            columns=("source", "preview"),
            show="headings",
            height=10,
            selectmode="extended",
        )
        self._files_tree.heading("source", text="Song")
        self._files_tree.column("source", width=600, anchor="w")
        self._files_tree.heading("preview", text="")
        self._files_tree.column("preview", width=40, anchor="center")
        yscroll = ttk.Scrollbar(
            table_wrap, orient="vertical", command=self._files_tree.yview
        )
        self._files_tree.configure(yscrollcommand=yscroll.set)
        self._files_tree.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")

        # Controls row
        controls = ctk.CTkFrame(frame, fg_color="transparent")
        controls.configure(height=40)
        controls.pack_propagate(False)
        controls.pack(fill="x", padx=8, pady=(0, 8))

        add_btn = ctk.CTkButton(
            controls, text="+", width=34, height=34, command=self._add_source_files
        )
        add_btn.pack(side="left")
        Tooltip(add_btn, "Add Song(s)")
        remove_btn = ctk.CTkButton(
            controls, text="-", width=34, height=34, command=self._remove_selected_files
        )
        remove_btn.pack(side="left", padx=(6, 0))
        Tooltip(remove_btn, "Remove Song")
        up_btn = ctk.CTkButton(
            controls,
            text="\u2191",
            width=34,
            height=34,
            command=lambda: self._move_selected_files(-1),
        )
        up_btn.pack(side="left", padx=(6, 0))
        Tooltip(up_btn, "Move Up")
        down_btn = ctk.CTkButton(
            controls,
            text="\u2193",
            width=34,
            height=34,
            command=lambda: self._move_selected_files(1),
        )
        down_btn.pack(side="left", padx=(6, 0))
        Tooltip(down_btn, "Move Down")
        save_mix_btn = ctk.CTkButton(
            controls, text="\U0001f4be", width=34, height=34, command=self._save_mix
        )
        save_mix_btn.pack(side="left", padx=(6, 0))
        Tooltip(save_mix_btn, "Save Mix")
        load_mix_btn = ctk.CTkButton(
            controls,
            text="\U0001f4c1",
            width=34,
            height=34,
            command=self._load_mix_file,
        )
        load_mix_btn.pack(side="left", padx=(6, 0))
        Tooltip(load_mix_btn, "Load Mix")
        clear_btn = ctk.CTkButton(
            controls, text="Clear", width=68, height=34, command=self._clear_files
        )
        clear_btn.pack(side="left", padx=(6, 0))
        Tooltip(clear_btn, "Clear List")
        action_slot = ctk.CTkFrame(controls, fg_color="transparent")
        action_slot.pack(side="right")

        # Progress bar
        self._build_msg_var = tk.StringVar(value="")
        self._progress_wrap = ctk.CTkFrame(frame, fg_color="transparent")
        ctk.CTkLabel(
            self._progress_wrap, textvariable=self._build_msg_var, anchor="w"
        ).pack(fill="x")
        self._progress = ctk.CTkProgressBar(self._progress_wrap, mode="determinate")
        self._progress.pack(fill="x", pady=(2, 0))
        self._progress.set(0.0)
        self._progress_wrap.pack(fill="x", padx=8, pady=(0, 6))
        self._progress_wrap.pack_forget()

        # Action buttons
        self._btn_cancel = ctk.CTkButton(
            action_slot, text="Cancel", width=94, height=34, command=self._on_cancel
        )
        self._btn_cancel.pack(side="right")
        self._btn_ok = ctk.CTkButton(
            action_slot, text="Create", width=94, height=34, command=self._on_ok
        )
        self._btn_ok.pack(side="right", padx=(0, 8))

        # Menu
        popup_menu = tk.Menu(self)
        popup_file_menu = tk.Menu(popup_menu, tearoff=0)
        popup_file_menu.add_command(label="Save", command=self._save_mix)
        popup_file_menu.add_command(label="Save As", command=self._save_mix_as)
        popup_file_menu.add_command(label="Load", command=self._load_mix_file)
        popup_menu.add_cascade(label="File", menu=popup_file_menu)
        self.configure(menu=popup_menu)

        # Bindings
        self._files_tree.bind("<Button-1>", self._on_tree_click)
        self._files_tree.bind("<ButtonRelease-1>", self._on_tree_release)
        self._files_tree.bind(
            "<Delete>", lambda _e=None: (self._remove_selected_files(), "break")[1]
        )
        self._files_tree.bind("<Control-KeyPress>", self._on_tree_ctrl_key, add="+")
        self._files_tree.bind("<Motion>", self._on_tree_motion)
        self._files_tree.bind("<Leave>", self._on_tree_leave)
        self.bind(
            "<Control-s>", lambda _e=None: (self._save_mix(), "break")[1], add="+"
        )
        self.bind(
            "<Control-S>", lambda _e=None: (self._save_mix(), "break")[1], add="+"
        )
        self.bind(
            "<Control-o>", lambda _e=None: (self._load_mix_file(), "break")[1], add="+"
        )
        self.bind(
            "<Control-O>", lambda _e=None: (self._load_mix_file(), "break")[1], add="+"
        )

        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self.bind("<Destroy>", lambda _e=None: self._stop_pulse(), add="+")

    # ------------------------------------------------------------------
    # File list management
    # ------------------------------------------------------------------

    def _redraw_files(self) -> None:
        for iid in self._files_tree.get_children():
            self._files_tree.delete(iid)
        for idx, fp in enumerate(self._song_files, start=1):
            self._files_tree.insert(
                "", "end", iid=str(idx), values=(fp.name, "\U0001f50a")
            )

    def _add_source_files(self) -> None:
        selected = filedialog.askopenfilenames(
            title="Add Song(s)",
            filetypes=[
                ("Audio", "*.ogg *.mp3 *.wav *.flac *.m4a *.aac *.wma"),
                ("All files", "*.*"),
            ],
            initialdir=str(self._app._audio_file_dialog_initial_dir()),
            parent=self,
        )
        if not selected:
            return
        for p in selected:
            fp = Path(p)
            if fp.exists() and fp.is_file():
                self._song_files.append(fp)
        self._app.last_song_pick_dir = Path(selected[0]).resolve().parent
        self._redraw_files()

    def _remove_selected_files(self) -> None:
        selected_idx = [int(x) - 1 for x in self._files_tree.selection()]
        if not selected_idx:
            return
        for idx in sorted(selected_idx, reverse=True):
            if 0 <= idx < len(self._song_files):
                self._song_files.pop(idx)
        self._redraw_files()

    def _move_selected_files(self, direction: int) -> None:
        selected_idx = sorted([int(x) - 1 for x in self._files_tree.selection()])
        if not selected_idx:
            return
        if direction < 0:
            for idx in selected_idx:
                if idx <= 0:
                    continue
                self._song_files[idx - 1], self._song_files[idx] = (
                    self._song_files[idx],
                    self._song_files[idx - 1],
                )
        else:
            for idx in reversed(selected_idx):
                if idx >= len(self._song_files) - 1:
                    continue
                self._song_files[idx + 1], self._song_files[idx] = (
                    self._song_files[idx],
                    self._song_files[idx + 1],
                )
        self._redraw_files()
        remap = []
        for idx in selected_idx:
            nxt = idx - 1 if direction < 0 else idx + 1
            nxt = max(0, min(len(self._song_files) - 1, nxt))
            remap.append(str(nxt + 1))
        self._files_tree.selection_set(remap)

    def _clear_files(self) -> None:
        self._song_files.clear()
        self._redraw_files()

    # ------------------------------------------------------------------
    # Persistence (snapshot / save / load)
    # ------------------------------------------------------------------

    def _mix_snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "name": self._song_name_var.get().strip(),
            "files": [str(p) for p in self._song_files],
        }

    def _apply_mix_snapshot(self, data: dict) -> bool:
        if not isinstance(data, dict):
            return False
        loaded_files: list[Path] = []
        for raw in data.get("files", []):
            p = Path(str(raw))
            if p.exists() and p.is_file():
                loaded_files.append(p)
        self._song_files.clear()
        self._song_files.extend(loaded_files)
        self._song_name_var.set(str(data.get("name", "") or self._song_name_var.get()))
        self._redraw_files()
        return True

    def _save_mix_to(self, target: Path) -> bool:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(self._mix_snapshot(), indent=2), encoding="utf-8"
            )
            self._mix_last_save_path = target
            return True
        except Exception as e:
            messagebox.showerror(
                "Mix Builder", f"Failed to save mix:\n{e}", parent=self
            )
            return False

    def _save_mix_as(self) -> None:
        default_name = _safe_song_stem(self._song_name_var.get().strip() or "New Mix")
        selected = filedialog.asksaveasfilename(
            title="Save Mix Project",
            defaultextension=".smbmix.json",
            filetypes=[("Moozic Mix Project", "*.smbmix.json"), ("JSON", "*.json")],
            initialdir=str(self._app._mix_saves_root()),
            initialfile=f"{default_name}.smbmix.json",
            parent=self,
        )
        if not selected:
            return
        self._save_mix_to(Path(selected))

    def _save_mix(self) -> None:
        if self._mix_last_save_path is None:
            self._save_mix_as()
            return
        self._save_mix_to(self._mix_last_save_path)

    def _load_mix_file(self) -> None:
        selected = filedialog.askopenfilename(
            title="Load Mix Project",
            filetypes=[("Moozic Mix Project", "*.smbmix.json"), ("JSON", "*.json")],
            initialdir=str(self._app._mix_saves_root()),
            parent=self,
        )
        if not selected:
            return
        path = Path(selected)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            messagebox.showerror(
                "Mix Builder", f"Failed to load mix:\n{e}", parent=self
            )
            return
        if self._apply_mix_snapshot(data):
            self._mix_last_save_path = path

    def _save_last_mix_state(self) -> None:
        try:
            self._app._mix_state_file().write_text(
                json.dumps(self._mix_snapshot(), indent=2), encoding="utf-8"
            )
        except Exception:
            pass

    def _load_last_mix_state(self) -> None:
        state_path = self._app._mix_state_file()
        if not state_path.exists():
            return
        try:
            data = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            return
        self._apply_mix_snapshot(data)

    # ------------------------------------------------------------------
    # Preview audio
    # ------------------------------------------------------------------

    def _stop_popup_preview(self) -> None:
        if self._popup_preview_proc is None:
            return
        self._app._stop_audio_handle(self._popup_preview_proc, timeout=0.4)
        try:
            if self._popup_preview_proc in self._app._aux_preview_procs:
                self._app._aux_preview_procs.remove(self._popup_preview_proc)
        except Exception:
            pass
        self._popup_preview_proc = None

    # ------------------------------------------------------------------
    # Tree event handlers
    # ------------------------------------------------------------------

    def _on_tree_click(self, event) -> str | None:
        row_id = self._files_tree.identify_row(event.y)
        col_id = self._files_tree.identify_column(event.x)
        if not row_id or col_id != "#2":
            return None
        idx = int(row_id) - 1
        if idx < 0 or idx >= len(self._song_files):
            return "break"
        if self._app.preview_backend == "ffplay" and self._app.preview_ffplay is None:
            self._build_msg_var.set(self._app._preview_unavailable_message())
            return "break"
        src = self._song_files[idx]
        self._stop_popup_preview()
        try:
            self._popup_preview_proc = self._app._start_audio_preview(src)
            if self._popup_preview_proc is None:
                self._build_msg_var.set(self._app._preview_unavailable_message())
                return "break"
            self._app._aux_preview_procs.append(self._popup_preview_proc)
        except Exception:
            self._popup_preview_proc = None
        return "break"

    def _on_tree_release(self, _event=None) -> None:
        self._stop_popup_preview()

    def _on_tree_motion(self, event) -> None:
        region = self._files_tree.identify("region", event.x, event.y)
        row_id = self._files_tree.identify_row(event.y)
        col_id = self._files_tree.identify_column(event.x)
        if region == "cell" and row_id and col_id == "#2":
            self._files_tree.configure(cursor="hand2")
            self._app._show_hover_tip(
                event.x_root, event.y_root, "Click and Hold to play"
            )
        else:
            self._files_tree.configure(cursor="")
            self._app._hide_hover_tip()

    def _on_tree_leave(self, _event=None) -> None:
        self._files_tree.configure(cursor="")
        self._app._hide_hover_tip()

    def _on_tree_ctrl_key(self, event) -> str | None:
        if self._app._is_key(event, KEYCODE_A, "a"):
            self._files_tree.selection_set(self._files_tree.get_children())
            return "break"
        return None

    # ------------------------------------------------------------------
    # Progress pulse
    # ------------------------------------------------------------------

    def _stop_pulse(self) -> None:
        self._pulse_active = False
        job = self._pulse_after_id
        self._pulse_after_id = None
        if job is None:
            return
        try:
            self.after_cancel(job)
        except Exception:
            pass

    def _pulse_progress(self) -> None:
        if not self._pulse_active:
            return
        try:
            if not self.winfo_exists():
                self._stop_pulse()
                return
            cur = float(self._progress.get())
            if cur < 0.88:
                nxt = min(0.88, cur + 0.025)
            elif cur < 0.96:
                if not self._phase_compiling:
                    self._build_msg_var.set("Compiling mix (please wait)...")
                    self._phase_compiling = True
                nxt = min(0.96, cur + 0.006)
            elif cur < 0.985:
                nxt = min(0.985, cur + 0.0015)
            else:
                nxt = cur
            self._progress.set(nxt)
            self._pulse_after_id = self.after(160, self._pulse_progress)
        except Exception:
            self._stop_pulse()

    # ------------------------------------------------------------------
    # Dialog actions
    # ------------------------------------------------------------------

    def _on_cancel(self) -> None:
        self._stop_pulse()
        self._stop_popup_preview()
        self._app._hide_hover_tip()
        self._save_last_mix_state()
        try:
            self._progress_wrap.pack_forget()
        except Exception:
            pass
        self.destroy()

    def _on_ok(self) -> None:
        name = self._song_name_var.get().strip()
        if not name:
            messagebox.showerror("Mix Builder", "Song Name is required.", parent=self)
            return
        if not self._song_files:
            messagebox.showerror(
                "Mix Builder", "Add at least one source file.", parent=self
            )
            return
        if self._build_in_progress:
            return

        src_root = audio_cache_root(self._app.audio_dir_active.resolve())
        src_root.mkdir(parents=True, exist_ok=True)
        out_stem = _safe_song_stem(name)
        out_path = src_root / f"{out_stem}.ogg"
        overwrite_existing = False
        if out_path.exists():
            overwrite_existing = bool(
                messagebox.askyesno(
                    "Overwrite Existing Mix",
                    f"A mix named '{out_path.name}' already exists.\n\nOverwrite it?",
                    parent=self,
                )
            )
            if not overwrite_existing:
                return

        self._build_in_progress = True
        self._build_msg_var.set("Building (please wait)...")
        self._progress.configure(mode="determinate")
        self._progress.set(0.02)
        if not self._progress_wrap.winfo_ismapped():
            self._progress_wrap.pack(fill="x", padx=8, pady=(0, 6))
        self._btn_ok.configure(state="disabled")
        self._btn_cancel.configure(state="disabled")

        self._pulse_active = True
        self._phase_compiling = False
        self._pulse_progress()

        def worker():
            try:
                out_file = create_song_from_sources(
                    name,
                    self._song_files,
                    self._app.audio_dir_active,
                    overwrite_existing=overwrite_existing,
                )

                def done_ok():
                    self._stop_pulse()
                    self._progress.set(1.0)
                    self._app.excluded_oggs.discard(out_file.name)
                    self._app.refresh_songs()
                    self._app._move_song_to_bottom(out_file.name)
                    self._app.status_var.set(f"Created song: {out_file.name}")
                    self._build_in_progress = False
                    self._stop_popup_preview()
                    self._save_last_mix_state()
                    self.destroy()

                self._app.after(0, done_ok)
            except BaseException as e:
                exc_type, exc_value, exc_traceback = sys.exc_info()
                err_detail = str(e).strip() or e.__class__.__name__
                log_path = _write_crash_log(
                    exc_type or type(e),
                    exc_value or e,
                    exc_traceback,
                    context="Create Mix worker exception",
                )

                def done_err():
                    self._stop_pulse()
                    self._progress.set(0.0)
                    self._build_msg_var.set("")
                    try:
                        self._progress_wrap.pack_forget()
                    except Exception:
                        pass
                    self._build_in_progress = False
                    self._btn_ok.configure(state="normal")
                    self._btn_cancel.configure(state="normal")
                    messagebox.showerror(
                        "Mix Builder",
                        f"{err_detail}\n\nCrash log: {log_path}",
                        parent=self,
                    )

                self._app.after(0, done_err)

        threading.Thread(target=worker, daemon=True).start()
