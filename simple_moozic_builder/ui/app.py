"""Main application window for Simple Moozic Builder.

Contains the top-level CustomTkinter window class ``SimpleMoozicBuilderUI``
and the module-level constants shared between the UI components.

Public API:
    SimpleMoozicBuilderUI
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

try:
    import customtkinter as ctk
except Exception as e:  # pragma: no cover
    raise SystemExit(
        "CustomTkinter is required. Install with: pip install customtkinter"
    ) from e

from PIL import Image, ImageTk

try:  # Optional spike dependency for preview playback.
    import miniaudio  # type: ignore
except Exception:
    miniaudio = None

from ..core.paths import (
    app_root,
    bundled_resource_root,
    bootstrap_runtime_folders,
    default_assets_root,
    default_audio_root,
    default_cover_root,
    default_output_root,
)
from ..audio.ffmpeg import locate_ffplay
from ..image.workshop import render_workshop_square_image
from .crash_log import _write_crash_log
from .audio_preview_mixin import AudioPreviewMixin
from .workshop_mixin import WorkshopOutputMixin
from .session_mixin import SessionPersistenceMixin
from .tree_events_mixin import TreeEventsMixin
from .build_mixin import BuildPipelineMixin
from .layout_mixin import LayoutMixin
from .song_table_mixin import SongTableMixin
from .mix_builder import MixBuilderPopup


from .constants import (  # noqa: E402
    KEYCODE_A,
    KEYCODE_O,
    KEYCODE_S,
    LAST_MIX_STATE_FILENAME,
    LAST_STATE_FILENAME,
    MAX_PREVIEW_TILES,
    RECENT_LIMIT,
    RECENT_LIST_FILENAME,
    STATE_SCHEMA_VERSION,
)


class SimpleMoozicBuilderUI(
    AudioPreviewMixin,
    WorkshopOutputMixin,
    SessionPersistenceMixin,
    TreeEventsMixin,
    BuildPipelineMixin,
    LayoutMixin,
    SongTableMixin,
    ctk.CTk,
):
    def __init__(self) -> None:
        super().__init__()
        self.title("Simple Moozic Builder - by Talismon")
        self.geometry("1320x820")

        bootstrap_runtime_folders()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        try:
            # Guard against corrupted DPI/shell state that can produce absurd window/dialog sizes.
            ctk.set_widget_scaling(1.0)
            ctk.set_window_scaling(1.0)
            cur_scale = float(self.tk.call("tk", "scaling"))
            if cur_scale < 0.8 or cur_scale > 2.5:
                self.tk.call("tk", "scaling", 1.3333333333)
        except Exception:
            pass

        self.assets_root = default_assets_root()
        self.cover_root = default_cover_root()
        self.audio_dir_active = default_audio_root()
        self.audio_dir_override: Path | None = None
        self.out_dir = default_output_root()
        self.workshop_dir_override: Path | None = None
        self.last_song_pick_dir = Path.home()
        self.last_image_pick_dir = (
            self.cover_root if self.cover_root.exists() else Path.home()
        )

        self.default_poster_path = self.assets_root / "poster" / "poster.png"
        self.poster_path: Path | None = (
            self.default_poster_path if self.default_poster_path.exists() else None
        )
        self.final_output_dir: Path | None = None
        self.track_rows: list[dict] = []
        self.track_settings: dict[str, dict] = {}
        self.excluded_oggs: set[str] = set()
        self.preview_images: list[ctk.CTkImage] = []
        self.preview_tile_overflow = False
        self.poster_thumb_top: ctk.CTkImage | None = None
        self.recent_projects: list[str] = []
        self.last_save_path: Path | None = None
        self.inline_editor = None
        self.preview_proc: object | None = None
        self.preview_ffplay = locate_ffplay()
        self.preview_backend = "ffplay"
        if miniaudio is not None:
            self.preview_backend = "miniaudio"
        if os.environ.get("SMB_PREVIEW_BACKEND", "").strip().lower() == "ffplay":
            self.preview_backend = "ffplay"
        self._aux_preview_procs: list[object] = []
        self._hover_tip_window: tk.Toplevel | None = None
        self._window_icon_image: tk.PhotoImage | None = None
        self._window_icon_images: list[tk.PhotoImage] = []
        self.cassette_switch_icon = self._load_ui_icon("CassIcon24.png")
        self.vinyl_switch_icon = self._load_ui_icon("VinylIcon24.png")

        self.mod_id_var = tk.StringVar(value="TM_MyPack")
        self.parent_mod_var = tk.StringVar(value="TrueMoozic")
        self.name_var = tk.StringVar(value="My Pack")
        self.author_var = tk.StringVar(value="")
        self.poster_add_name_var = tk.BooleanVar(value=True)
        self.poster_var = tk.StringVar(
            value="poster.png" if self.poster_path else "Select poster"
        )
        self.audio_status_var = tk.StringVar(value=f"/{self.audio_dir_active.name}")
        self.filter_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="Ready")
        self.completion_var = tk.StringVar(value="")

        self.selected_ogg_name: str | None = None
        self.bulk_cassette_var = tk.BooleanVar(value=True)
        self.bulk_vinyl_var = tk.BooleanVar(value=True)
        self.global_vinyl_mask_var = tk.StringVar(value="inside")
        self.build_progress_var = tk.DoubleVar(value=0.0)

        self.sort_state: dict[str, bool] = {}
        self._native_dialog_active = False

        self._load_recent_projects()
        self._build_layout()
        self._apply_window_icon(self)
        self._update_top_poster_preview(self.poster_path)
        self.name_var.trace_add(
            "write", lambda *_: self._update_top_poster_preview(self.poster_path)
        )
        self._bind_shortcuts()
        self._load_last_session_state()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _load_ui_icon(self, filename: str) -> ctk.CTkImage | None:
        exe_dir = (
            Path(sys.executable).resolve().parent
            if getattr(sys, "frozen", False)
            else None
        )
        meipass = (
            Path(getattr(sys, "_MEIPASS", ""))
            if getattr(sys, "_MEIPASS", None)
            else None
        )
        module_dir = Path(__file__).resolve().parent
        roots = [
            app_root(),
            bundled_resource_root(),
            module_dir,
        ]
        if exe_dir is not None:
            roots.append(exe_dir)
        if meipass is not None:
            roots.append(meipass)
        candidates = []
        for root in roots:
            candidates.append(root / "smb_icons" / filename)
            candidates.append(root / "_internal" / "smb_icons" / filename)
        icon_path = next((p for p in candidates if p.exists() and p.is_file()), None)
        if icon_path is None:
            return None
        try:
            with Image.open(icon_path) as im:
                rgba = im.convert("RGBA")
            size = rgba.size
            return ctk.CTkImage(light_image=rgba, dark_image=rgba, size=size)
        except Exception:
            return None

    def _bind_shortcuts(self) -> None:
        self.bind_all("<Control-s>", self._on_ctrl_s, add="+")
        self.bind_all("<Control-S>", self._on_ctrl_s, add="+")
        self.bind_all("<Control-o>", self._on_ctrl_o, add="+")
        self.bind_all("<Control-O>", self._on_ctrl_o, add="+")
        self.bind_all("<Control-KeyPress>", self._on_ctrl_keypress, add="+")

    def _on_ctrl_s(self, _event=None):
        self.menu_save()
        return "break"

    def _on_ctrl_o(self, _event=None):
        self.menu_load()
        return "break"

    def _is_key(self, event, target_keycode: int, target_keysym: str) -> bool:
        keysym = (getattr(event, "keysym", "") or "").lower()
        keycode = getattr(event, "keycode", None)
        return keycode == target_keycode or keysym == target_keysym

    def _on_ctrl_keypress(self, event):
        if self._is_key(event, KEYCODE_S, "s"):
            return self._on_ctrl_s(event)
        if self._is_key(event, KEYCODE_O, "o"):
            return self._on_ctrl_o(event)
        return None

    def on_close(self) -> None:
        self.stop_preview()
        self._hide_hover_tip()
        for proc in list(self._aux_preview_procs):
            try:
                proc.terminate()
            except Exception:
                pass
        self._aux_preview_procs.clear()
        self._save_last_session_state()
        self.destroy()

    def report_callback_exception(self, exc, val, tb):
        log_path = _write_crash_log(exc, val, tb, context="Tk callback exception")
        try:
            messagebox.showerror(
                "Unexpected Error",
                f"An unexpected error occurred.\n\nA crash log was written to:\n{log_path}",
                parent=self,
            )
        except Exception:
            pass

    def _apply_window_icon(self, window: tk.Misc) -> None:
        if getattr(window, "_smb_icon_applied", False):
            return
        base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        icon_ico = base_dir / "icon.ico"
        if icon_ico.exists():
            try:
                window.iconbitmap(default=str(icon_ico))
                setattr(window, "_smb_icon_applied", True)
            except Exception:
                pass
        # Apply iconphoto only once to the main window for sharper taskbar rendering.
        # Avoiding repeated/popup iconphoto calls prevents native Tk instability.
        if window is self and not self._window_icon_images and icon_ico.exists():
            try:
                ico_img = Image.open(icon_ico).convert("RGBA")
                for size in (256, 128, 64, 48, 40, 32, 24, 20, 16):
                    im = ico_img.resize((size, size), Image.LANCZOS)
                    self._window_icon_images.append(ImageTk.PhotoImage(im))
                if self._window_icon_images:
                    self._window_icon_image = self._window_icon_images[0]
                    self.iconphoto(True, *self._window_icon_images)
            except Exception:
                pass

    def _guard_popup_default_ctk_icon_reset(self, popup: tk.Misc) -> None:
        if sys.platform.startswith("win") is False:
            return
        try:
            original_iconbitmap = popup.iconbitmap
        except Exception:
            return

        def guarded_iconbitmap(bitmap=None, default=None):
            blob = f"{bitmap}|{default}"
            if "CustomTkinter_icon_Windows.ico" in blob:
                return None
            return original_iconbitmap(bitmap, default)

        try:
            popup.iconbitmap = guarded_iconbitmap  # type: ignore[attr-defined]
        except Exception:
            pass

    def _update_selection_status_hint(self) -> None:
        if self.preview_proc is not None:
            return
        selected = list(self.tree.selection()) if hasattr(self, "tree") else []
        if len(selected) <= 1:
            if self.status_var.get().startswith("Selected:"):
                if (
                    self.final_output_dir is not None
                    and self.build_progress_var.get() >= 1.0
                ):
                    self.status_var.set(f"Build complete: {self.final_output_dir}")
                else:
                    self.status_var.set("Ready")
            return
        c = 0
        v = 0
        for key in selected:
            cfg = self.track_settings.get(key, {})
            if cfg.get("cassette"):
                c += 1
            if cfg.get("vinyl"):
                v += 1
        self.status_var.set(f"Selected: Cassette {c} | Vinyl {v}")

    def _audio_file_dialog_initial_dir(self) -> Path:
        if self.last_song_pick_dir.exists():
            return self.last_song_pick_dir
        if self.audio_dir_active.exists():
            return self.audio_dir_active
        return Path.home()

    def _image_file_dialog_initial_dir(self) -> Path:
        if self.last_image_pick_dir.exists():
            return self.last_image_pick_dir
        if self.cover_root.exists():
            return self.cover_root
        return Path.home()

    def open_song_builder_popup(self) -> None:
        MixBuilderPopup(self)

    def _pick_active_audio_dir(self) -> Path:
        target = self.audio_dir_override or self.audio_dir_active
        target.mkdir(parents=True, exist_ok=True)
        self.audio_dir_active = target
        self.audio_status_var.set(f"/{target.name}")
        self._refresh_audio_source_button_text()
        return target

    def pick_audio_source(self) -> None:
        initial = (
            self.audio_dir_active if self.audio_dir_active.exists() else Path.home()
        )
        selected = filedialog.askdirectory(
            title="Select .ogg output folder", initialdir=str(initial), parent=self
        )
        if selected:
            self.audio_dir_override = Path(selected)
            self.audio_dir_active = self.audio_dir_override
            self.audio_status_var.set(f"/{self.audio_dir_override.name}")
            self._refresh_audio_source_button_text()
            self.refresh_songs()

    def _refresh_audio_source_button_text(self) -> None:
        if hasattr(self, "audio_source_button"):
            self.audio_source_button.configure(text=self.audio_status_var.get())

    def pick_poster(self) -> None:
        selected = filedialog.askopenfilename(
            title="Select workshop poster",
            initialdir=str(self._image_file_dialog_initial_dir()),
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.webp;*.bmp")],
            parent=self,
        )
        if selected:
            self.poster_path = Path(selected)
            self.last_image_pick_dir = self.poster_path.resolve().parent
            self.poster_var.set(self.poster_path.name)
            self._update_top_poster_preview(self.poster_path)

    def on_poster_preview_right_click(self, event) -> str:
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Clear", command=self.clear_workshop_poster)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
        return "break"

    def clear_workshop_poster(self) -> None:
        if self.default_poster_path.exists():
            self.poster_path = self.default_poster_path
            self.poster_var.set(self.default_poster_path.name)
            self.status_var.set("Workshop poster reset to default")
        else:
            self.poster_path = None
            self.poster_var.set("Select poster")
            self.status_var.set("Workshop poster cleared")
        self._update_top_poster_preview(self.poster_path)

    def _update_top_poster_preview(self, poster: Path | None) -> None:
        if poster is None or not poster.exists():
            self.poster_top_preview.configure(text="Poster", image=None)
            self.poster_thumb_top = None
            return
        try:
            mod_name = (
                self.name_var.get().strip()
                or self.mod_id_var.get().strip()
                or "Untitled"
            )
            im = render_workshop_square_image(
                source=poster,
                out_size=128,
                mod_name=mod_name,
                add_name_overlay=bool(self.poster_add_name_var.get()),
            ).convert("RGB")
            im.thumbnail((76, 76), Image.LANCZOS)
            photo = ctk.CTkImage(light_image=im, dark_image=im, size=im.size)
            self.poster_thumb_top = photo
            self.poster_top_preview.configure(text="", image=photo)
        except Exception:
            self.poster_top_preview.configure(text="Poster", image=None)
            self.poster_thumb_top = None

    def apply_poster_to_all(self) -> None:
        if self.poster_path is None:
            self.status_var.set("Select workshop poster first to apply poster override")
            return
        for name in self.track_settings:
            self.track_settings[name]["cover"] = str(self.poster_path)
        self._redraw_tree()
        self.status_var.set("All songs set to poster cover")

    def apply_default_to_all(self) -> None:
        for name in self.track_settings:
            self.track_settings[name]["cover"] = None
        self._redraw_tree()
        self.status_var.set("All songs set to mod default cover")

    def clear_preview(self) -> None:
        confirm = messagebox.askyesno(
            "Clear Session",
            "Start a new project?\n\nClear last-save state and reset inputs to defaults?",
        )
        if not confirm:
            return
        for child in self.preview_scroll.winfo_children():
            child.destroy()
        self.preview_images.clear()
        self.build_progress_var.set(0.0)
        self.final_output_dir = None
        self.last_save_path = None

        self.mod_id_var.set("TM_MyPack")
        self.parent_mod_var.set("TrueMoozic")
        self.name_var.set("My Pack")
        self.author_var.set("")
        self.poster_path = self.default_poster_path
        if not self.poster_path.exists():
            self.poster_path = None
        self.poster_var.set(
            self.poster_path.name if self.poster_path else "Select poster"
        )
        self._update_top_poster_preview(self.poster_path)
        self.global_vinyl_mask_var.set("inside")
        self._refresh_global_vinyl_mask_button()
        self.audio_dir_override = None
        self.audio_dir_active = default_audio_root()
        self.last_song_pick_dir = Path.home()
        self.last_image_pick_dir = (
            self.cover_root if self.cover_root.exists() else Path.home()
        )
        self.audio_status_var.set(f"/{self.audio_dir_active.name}")
        self._refresh_audio_source_button_text()
        self.track_settings.clear()
        self.excluded_oggs.clear()
        self.filter_var.set("")
        self.completion_var.set("Cassettes \U0001f4fc - 0    Vinyls \U0001f4bf - 0")
        self.refresh_songs()

        state_path = self._state_file()
        if state_path.exists():
            try:
                state_path.unlink()
            except Exception:
                pass
        self.status_var.set("Session cleared")
