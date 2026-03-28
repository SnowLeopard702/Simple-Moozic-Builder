"""Session persistence mixin for SimpleMoozicBuilderUI.

Provides methods for saving/loading project files, recent projects menu,
and auto-restoring the last session state on startup.

Expected ``self`` attributes (set by SimpleMoozicBuilderUI.__init__):
    - mod_id_var: tk.StringVar
    - parent_mod_var: tk.StringVar
    - name_var: tk.StringVar
    - author_var: tk.StringVar
    - poster_path: Path | None
    - poster_var: tk.StringVar
    - poster_add_name_var: tk.BooleanVar
    - audio_dir_active: Path
    - audio_dir_override: Path | None
    - audio_status_var: tk.StringVar
    - last_song_pick_dir: Path
    - last_image_pick_dir: Path
    - out_dir: Path
    - workshop_dir_override: Path | None
    - global_vinyl_mask_var: tk.StringVar
    - track_settings: dict
    - track_rows: list[dict]
    - excluded_oggs: set[str]
    - filter_var: tk.StringVar
    - recent_projects: list[str]
    - recent_menu: tk.Menu  (may not exist on early startup — guarded with hasattr)
    - last_save_path: Path | None
    - status_var: tk.StringVar
"""

from __future__ import annotations

import json
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import TYPE_CHECKING

from ..core.paths import app_root
from .constants import (
    LAST_MIX_STATE_FILENAME,
    LAST_STATE_FILENAME,
    RECENT_LIMIT,
    RECENT_LIST_FILENAME,
    STATE_SCHEMA_VERSION,
)

if TYPE_CHECKING:
    pass


class SessionPersistenceMixin:
    """Mixin providing project save/load, recent projects, and session restore.

    No ``__init__`` — all state must be initialised by the host class.
    """

    # ------------------------------------------------------------------
    # Path helpers
    # ------------------------------------------------------------------

    def _state_file(self) -> Path:
        return app_root() / LAST_STATE_FILENAME

    def _recent_file(self) -> Path:
        return app_root() / RECENT_LIST_FILENAME

    def _saves_root(self) -> Path:
        root = app_root() / "Saves"
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _pack_saves_root(self) -> Path:
        root = self._saves_root() / "packs"
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _mix_saves_root(self) -> Path:
        root = self._saves_root() / "mixes"
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _mix_state_file(self) -> Path:
        return app_root() / LAST_MIX_STATE_FILENAME

    # ------------------------------------------------------------------
    # Snapshot
    # ------------------------------------------------------------------

    def _project_snapshot(self) -> dict:
        return {
            "schema_version": STATE_SCHEMA_VERSION,
            "mod_id": self.mod_id_var.get().strip(),  # type: ignore[attr-defined]
            "parent_mod_id": self.parent_mod_var.get().strip(),  # type: ignore[attr-defined]
            "name": self.name_var.get().strip(),  # type: ignore[attr-defined]
            "author": self.author_var.get().strip(),  # type: ignore[attr-defined]
            "poster_path": str(self.poster_path) if self.poster_path else None,  # type: ignore[attr-defined]
            "add_name_to_poster": bool(self.poster_add_name_var.get()),  # type: ignore[attr-defined]
            "ogg_output_dir": str(self.audio_dir_active),  # type: ignore[attr-defined]
            "last_song_pick_dir": str(self.last_song_pick_dir),  # type: ignore[attr-defined]
            "last_image_pick_dir": str(self.last_image_pick_dir),  # type: ignore[attr-defined]
            "output_dir": str(self.out_dir),  # type: ignore[attr-defined]
            "workshop_dir": str(self.workshop_dir_override)  # type: ignore[attr-defined]
            if self.workshop_dir_override  # type: ignore[attr-defined]
            else None,
            "global_vinyl_mask": (self.global_vinyl_mask_var.get() or "inside")  # type: ignore[attr-defined]
            .strip()
            .lower(),
            "track_settings": self.track_settings,  # type: ignore[attr-defined]
            "song_order": [row["ogg"].name for row in self.track_rows],  # type: ignore[attr-defined]
            "excluded_oggs": sorted(self.excluded_oggs),  # type: ignore[attr-defined]
            "filter_text": self.filter_var.get(),  # type: ignore[attr-defined]
        }

    def _apply_snapshot(self, data: dict) -> None:
        self.mod_id_var.set(str(data.get("mod_id", "") or self.mod_id_var.get()))  # type: ignore[attr-defined]
        self.parent_mod_var.set(  # type: ignore[attr-defined]
            str(data.get("parent_mod_id", "") or self.parent_mod_var.get())  # type: ignore[attr-defined]
        )
        self.name_var.set(str(data.get("name", "") or self.name_var.get()))  # type: ignore[attr-defined]
        self.author_var.set(str(data.get("author", "") or ""))  # type: ignore[attr-defined]

        audio_source_raw = data.get("ogg_output_dir") or data.get("audio_source")
        if audio_source_raw:
            p = Path(audio_source_raw)
            if p.exists():
                self.audio_dir_override = p  # type: ignore[attr-defined]
                self.audio_dir_active = p  # type: ignore[attr-defined]
                self.audio_status_var.set(f"/{p.name}")  # type: ignore[attr-defined]
                self._refresh_audio_source_button_text()  # type: ignore[attr-defined]

        last_song_pick_raw = data.get("last_song_pick_dir")
        if last_song_pick_raw:
            p = Path(last_song_pick_raw)
            if p.exists() and p.is_dir():
                self.last_song_pick_dir = p  # type: ignore[attr-defined]

        last_image_pick_raw = data.get("last_image_pick_dir")
        if not last_image_pick_raw:
            last_image_pick_raw = data.get("image_source")
        if last_image_pick_raw:
            p = Path(last_image_pick_raw)
            if p.exists() and p.is_dir():
                self.last_image_pick_dir = p  # type: ignore[attr-defined]

        output_raw = data.get("output_dir")
        if output_raw:
            p = Path(output_raw)
            if p.exists():
                self.out_dir = p  # type: ignore[attr-defined]

        workshop_raw = data.get("workshop_dir")
        if workshop_raw:
            wp = Path(workshop_raw)
            if wp.exists():
                self.workshop_dir_override = wp  # type: ignore[attr-defined]

        mask = (data.get("global_vinyl_mask") or "inside").strip().lower()
        self.apply_global_vinyl_mask(mask)  # type: ignore[attr-defined]

        poster_raw = data.get("poster_path")
        add_name_to_poster = data.get("add_name_to_poster")
        if add_name_to_poster is not None:
            self.poster_add_name_var.set(bool(add_name_to_poster))  # type: ignore[attr-defined]
        if poster_raw:
            p = Path(poster_raw)
            if p.exists():
                self.poster_path = p  # type: ignore[attr-defined]
                self.poster_var.set(p.name)  # type: ignore[attr-defined]
                self._update_top_poster_preview(p)  # type: ignore[attr-defined]
        else:
            self._update_top_poster_preview(self.poster_path)  # type: ignore[attr-defined]

        loaded_settings = data.get("track_settings") or {}
        if isinstance(loaded_settings, dict):
            self.track_settings = {  # type: ignore[attr-defined]
                str(k): dict(v) if isinstance(v, dict) else {}
                for k, v in loaded_settings.items()
            }
        excluded = data.get("excluded_oggs") or []
        if isinstance(excluded, list):
            self.excluded_oggs = {str(x) for x in excluded}  # type: ignore[attr-defined]
        self.filter_var.set(str(data.get("filter_text", "") or ""))  # type: ignore[attr-defined]

        self.refresh_songs()  # type: ignore[attr-defined]

        song_order = data.get("song_order")
        if isinstance(song_order, list) and song_order:
            order_map = {name: idx for idx, name in enumerate(song_order)}
            self.track_rows.sort(  # type: ignore[attr-defined]
                key=lambda row: order_map.get(row["ogg"].name, len(order_map))
            )
            self._redraw_tree()  # type: ignore[attr-defined]

    # ------------------------------------------------------------------
    # Recent projects
    # ------------------------------------------------------------------

    def _load_recent_projects(self) -> None:
        path = self._recent_file()
        if not path.exists():
            self.recent_projects = []  # type: ignore[attr-defined]
            return
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                self.recent_projects = [str(x) for x in raw if isinstance(x, str)]  # type: ignore[attr-defined]
            else:
                self.recent_projects = []  # type: ignore[attr-defined]
        except Exception:
            self.recent_projects = []  # type: ignore[attr-defined]

    def _save_recent_projects(self) -> None:
        path = self._recent_file()
        try:
            path.write_text(
                json.dumps(self.recent_projects[:RECENT_LIMIT], indent=2),  # type: ignore[attr-defined]
                encoding="utf-8",
            )
        except Exception:
            pass

    def _push_recent_project(self, path: Path) -> None:
        p = str(path.resolve())
        self.recent_projects = [x for x in self.recent_projects if x != p]  # type: ignore[attr-defined]
        self.recent_projects.insert(0, p)  # type: ignore[attr-defined]
        self.recent_projects = self.recent_projects[:RECENT_LIMIT]  # type: ignore[attr-defined]
        self._save_recent_projects()
        self._refresh_recent_menu()

    def _refresh_recent_menu(self) -> None:
        if not hasattr(self, "recent_menu"):
            return
        self.recent_menu.delete(0, "end")  # type: ignore[attr-defined]
        if not self.recent_projects:  # type: ignore[attr-defined]
            self.recent_menu.add_command(label="(Empty)", state="disabled")  # type: ignore[attr-defined]
            return
        for i, path_str in enumerate(self.recent_projects[:RECENT_LIMIT], start=1):  # type: ignore[attr-defined]
            label = f"{i}. {path_str}"
            self.recent_menu.add_command(  # type: ignore[attr-defined]
                label=label, command=lambda p=path_str: self._load_from_path(Path(p))
            )

    # ------------------------------------------------------------------
    # File I/O
    # ------------------------------------------------------------------

    def _write_project_file(self, target: Path) -> bool:
        try:
            self.update_idletasks()  # type: ignore[attr-defined]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(self._project_snapshot(), indent=2), encoding="utf-8"
            )
            self.last_save_path = target  # type: ignore[attr-defined]
            self._push_recent_project(target)
            self.status_var.set(f"Saved project: {target}")  # type: ignore[attr-defined]
            return True
        except Exception as e:
            messagebox.showerror("Save failed", str(e))
            return False

    def _read_project_file(self, source: Path) -> bool:
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Invalid project file format")
            self._apply_snapshot(data)
            self.last_save_path = source  # type: ignore[attr-defined]
            self._push_recent_project(source)
            self.status_var.set(f"Loaded project: {source}")  # type: ignore[attr-defined]
            return True
        except Exception as e:
            messagebox.showerror("Load failed", str(e))
            return False

    def menu_save(self) -> None:
        if self.last_save_path is None:  # type: ignore[attr-defined]
            self.menu_save_as()
            return
        self._write_project_file(self.last_save_path)  # type: ignore[attr-defined]

    def menu_save_as(self) -> None:
        selected = filedialog.asksaveasfilename(
            title="Save Moozic Builder Project",
            defaultextension=".smbproj.json",
            filetypes=[
                ("Moozic Builder Project", "*.smbproj.json"),
                ("JSON", "*.json"),
            ],
            initialdir=str(self._pack_saves_root()),
            parent=self,  # type: ignore[arg-type]
        )
        if not selected:
            return
        self._write_project_file(Path(selected))

    def menu_load(self) -> None:
        selected = filedialog.askopenfilename(
            title="Load Moozic Builder Project",
            filetypes=[
                ("Moozic Builder Project", "*.smbproj.json"),
                ("JSON", "*.json"),
            ],
            initialdir=str(self._pack_saves_root()),
            parent=self,  # type: ignore[arg-type]
        )
        if not selected:
            return
        self._load_from_path(Path(selected))

    def _load_from_path(self, path: Path) -> None:
        if not path.exists():
            messagebox.showwarning("Missing file", f"Project file not found:\n{path}")
            self.recent_projects = [x for x in self.recent_projects if x != str(path)]  # type: ignore[attr-defined]
            self._save_recent_projects()
            self._refresh_recent_menu()
            return
        self._read_project_file(path)

    def _save_last_session_state(self) -> None:
        try:
            self.update_idletasks()  # type: ignore[attr-defined]
            self._state_file().write_text(
                json.dumps(self._project_snapshot(), indent=2), encoding="utf-8"
            )
        except Exception:
            pass

    def _load_last_session_state(self) -> None:
        path = self._state_file()
        if not path.exists():
            self.refresh_songs()  # type: ignore[attr-defined]
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._apply_snapshot(data)
                self.status_var.set("Restored previous session")  # type: ignore[attr-defined]
                return
        except Exception:
            pass
        self.refresh_songs()  # type: ignore[attr-defined]
