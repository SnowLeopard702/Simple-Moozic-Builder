"""Song table management mixin for SimpleMoozicBuilderUI.

Mixin for SimpleMoozicBuilderUI. Expects the host class to provide
the following instance attributes (set in __init__):

    self.track_rows: list[dict]
    self.track_settings: dict[str, dict]
    self.excluded_oggs: set[str]
    self.audio_dir_active: Path
    self.audio_dir_override: Path | None
    self.audio_status_var: tk.StringVar
    self.filter_var: tk.StringVar
    self.status_var: tk.StringVar
    self.global_vinyl_mask_var: tk.StringVar
    self.bulk_cassette_var: tk.BooleanVar
    self.bulk_vinyl_var: tk.BooleanVar
    self.poster_path: Path | None
    self.last_song_pick_dir: Path
    self.sort_state: dict[str, bool]
    self.tree: ttk.Treeview

Public API:
    _song_status_for_paths(source, ogg) -> tuple[str, str]
    _register_linked_song(source_file) -> str | None
    _move_song_to_bottom(song_name) -> None
    add_song_files() -> None
    _move_selected_rows(direction) -> None
    move_selected_songs_up() -> None
    move_selected_songs_down() -> None
    open_selected_file_location(row_key) -> None
    clear_selected_posters() -> None
    clear_selected_b_sides() -> None
    convert_selected_songs() -> None
    remove_selected_songs() -> None
    manual_refresh_songs() -> None
    refresh_songs() -> None
    _fuzzy_match(text, query) -> bool
    _visible_rows() -> list[dict]
    on_filter_change(_event) -> None
    _selected_keys(fallback_row_id) -> list[str]
    _redraw_tree() -> None
    apply_global_vinyl_mask(value) -> None
    toggle_global_vinyl_mask() -> None
    _refresh_global_vinyl_mask_button() -> None
    sort_by_column(col) -> None
    bulk_set(key, value) -> None
    _refresh_bulk_switches() -> None
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from tkinter import filedialog
from typing import TYPE_CHECKING

from ..core.constants import AudioTrackEntry
from ..audio.workspace import audio_cache_root, ensure_audio_workspace
from ..audio.catalog import refresh_song_catalog
from ..audio.convert import convert_single_audio_file

if TYPE_CHECKING:
    from .app import SimpleMoozicBuilderUI


class SongTableMixin:
    """Song catalog, treeview rendering, and bulk operations for SimpleMoozicBuilderUI."""

    def _song_status_for_paths(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        source: Path,
        ogg: Path,
    ) -> tuple[str, str]:
        if source.suffix.lower() == ".ogg":
            return "ready", "source ogg"
        if not ogg.exists():
            return "needs convert", "not converted"
        try:
            src_mtime = source.stat().st_mtime
            ogg_mtime = ogg.stat().st_mtime
            if ogg_mtime >= src_mtime:
                return "ready", "up-to-date"
            return "stale", "source newer"
        except Exception:
            return "ready", "up-to-date"

    def _register_linked_song(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        source_file: Path,
    ) -> str | None:
        src = source_file.resolve()
        if not src.exists() or not src.is_file():
            return None
        if src.suffix.lower() not in {
            ".ogg",
            ".mp3",
            ".wav",
            ".flac",
            ".m4a",
            ".aac",
            ".wma",
        }:
            return None
        cache_root = audio_cache_root(self.audio_dir_active.resolve())  # type: ignore[attr-defined]
        ogg_name = src.name if src.suffix.lower() == ".ogg" else f"{src.stem}.ogg"
        key = ogg_name
        cfg = self.track_settings.setdefault(key, {})  # type: ignore[attr-defined]
        cfg["source_path"] = str(src)
        cfg["cached_ogg_path"] = str(cache_root / ogg_name)
        self.excluded_oggs.discard(key)  # type: ignore[attr-defined]
        return key

    def _move_song_to_bottom(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        song_name: str,
    ) -> None:
        idx = next(
            (
                i
                for i, row in enumerate(self.track_rows)
                if row["ogg"].name == song_name
            ),  # type: ignore[attr-defined]
            None,
        )
        if idx is None:
            return
        row = self.track_rows.pop(idx)  # type: ignore[attr-defined]
        self.track_rows.append(row)  # type: ignore[attr-defined]
        self._redraw_tree()  # type: ignore[attr-defined]

    def add_song_files(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        selected = filedialog.askopenfilenames(
            title="Add Song(s)",
            filetypes=[
                ("Audio", "*.ogg *.mp3 *.wav *.flac *.m4a *.aac *.wma"),
                ("All files", "*.*"),
            ],
            initialdir=str(self._audio_file_dialog_initial_dir()),  # type: ignore[attr-defined]
            parent=self,
        )
        if not selected:
            return
        added_names: list[str] = []
        for p in selected:
            key = self._register_linked_song(Path(p))
            if key:
                added_names.append(key)
        if selected:
            self.last_song_pick_dir = Path(selected[0]).resolve().parent  # type: ignore[attr-defined]
        self.refresh_songs()  # type: ignore[attr-defined]
        for name in added_names:
            self._move_song_to_bottom(name)
        self.status_var.set(f"Added {len(added_names)} song file(s)")  # type: ignore[attr-defined]

    def _move_selected_rows(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        direction: int,
    ) -> None:
        selected = list(self.tree.selection())  # type: ignore[attr-defined]
        if not selected:
            return
        order = [row["ogg"].name for row in self.track_rows]  # type: ignore[attr-defined]
        if direction < 0:
            for key in sorted(selected, key=lambda k: order.index(k)):
                idx = order.index(key)
                if idx > 0:
                    order[idx], order[idx - 1] = order[idx - 1], order[idx]
        else:
            for key in sorted(selected, key=lambda k: order.index(k), reverse=True):
                idx = order.index(key)
                if idx < len(order) - 1:
                    order[idx], order[idx + 1] = order[idx + 1], order[idx]
        rank = {name: i for i, name in enumerate(order)}
        self.track_rows.sort(key=lambda row: rank.get(row["ogg"].name, len(rank)))  # type: ignore[attr-defined]
        self._redraw_tree()  # type: ignore[attr-defined]
        for key in selected:
            if key in self.tree.get_children():  # type: ignore[attr-defined]
                self.tree.selection_add(key)  # type: ignore[attr-defined]

    def move_selected_songs_up(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        self._move_selected_rows(-1)

    def move_selected_songs_down(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        self._move_selected_rows(1)

    def open_selected_file_location(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        row_key: str | None = None,
    ) -> None:
        selected = self._selected_keys()  # type: ignore[attr-defined]
        key = row_key or (selected[0] if selected else None)
        if not key:
            return
        row = next((r for r in self.track_rows if r["ogg"].name == key), None)  # type: ignore[attr-defined]
        if not row:
            return
        target_file = row["ogg"] if row["ogg"].exists() else row["source"]
        if not target_file.exists():
            return
        try:
            target_str = str(target_file.resolve())
            if sys.platform.startswith("win"):
                subprocess.Popen(["explorer.exe", "/select,", target_str])
            elif sys.platform.startswith("darwin"):
                subprocess.Popen(["open", "-R", target_str])
            else:
                subprocess.Popen(["xdg-open", str(target_file.parent)])
        except Exception:
            target = target_file.parent
            if target.exists():
                os.startfile(str(target))

    def clear_selected_posters(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        selected = self._selected_keys()  # type: ignore[attr-defined]
        if not selected:
            return
        for key in selected:
            self.track_settings.setdefault(key, {})["cover"] = None  # type: ignore[attr-defined]
        self._redraw_tree()  # type: ignore[attr-defined]
        self.status_var.set(f"Cleared poster on {len(selected)} song(s)")  # type: ignore[attr-defined]

    def clear_selected_b_sides(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        selected = self._selected_keys()  # type: ignore[attr-defined]
        if not selected:
            return
        for key in selected:
            self.track_settings.setdefault(key, {})["b_side"] = None  # type: ignore[attr-defined]
        self._redraw_tree()  # type: ignore[attr-defined]
        self.status_var.set(f"Cleared B-side on {len(selected)} song(s)")  # type: ignore[attr-defined]

    def convert_selected_songs(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        selected = self._selected_keys()  # type: ignore[attr-defined]
        if not selected:
            return
        converted = 0
        errors = 0
        for key in selected:
            row = next((r for r in self.track_rows if r["ogg"].name == key), None)  # type: ignore[attr-defined]
            if not row:
                continue
            try:
                entry = convert_single_audio_file(
                    row["source"],
                    self.audio_dir_active,
                    force=True,  # type: ignore[attr-defined]
                )
                row["status"] = entry.status
                row["detail"] = entry.detail
                converted += 1
            except Exception:
                errors += 1
        self.refresh_songs()  # type: ignore[attr-defined]
        for key in selected:
            if key in self.tree.get_children():  # type: ignore[attr-defined]
                self.tree.selection_add(key)  # type: ignore[attr-defined]
        if errors:
            self.status_var.set(f"Converted {converted} song(s), {errors} failed")  # type: ignore[attr-defined]
        else:
            self.status_var.set(f"Converted {converted} song(s)")  # type: ignore[attr-defined]

    def remove_selected_songs(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        selected = self._selected_keys()  # type: ignore[attr-defined]
        if not selected:
            return
        for key in selected:
            self.excluded_oggs.add(key)  # type: ignore[attr-defined]
            self.track_settings.pop(key, None)  # type: ignore[attr-defined]
        self.track_rows = [  # type: ignore[attr-defined]
            r
            for r in self.track_rows
            if r["ogg"].name not in self.excluded_oggs  # type: ignore[attr-defined]
        ]
        self._redraw_tree()  # type: ignore[attr-defined]
        self.status_var.set(f"Removed {len(selected)} song(s) from list")  # type: ignore[attr-defined]

    def manual_refresh_songs(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        self.refresh_songs()  # type: ignore[attr-defined]

    def refresh_songs(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        self.audio_dir_active = self._pick_active_audio_dir()  # type: ignore[attr-defined]
        prev_order = [row["ogg"].name for row in self.track_rows]  # type: ignore[attr-defined]
        prev_order_map = {name: idx for idx, name in enumerate(prev_order)}
        rows = refresh_song_catalog(self.audio_dir_active)  # type: ignore[attr-defined]
        row_map = {r.ogg.name: r for r in rows}
        _, cache_root = ensure_audio_workspace(self.audio_dir_active.resolve())  # type: ignore[attr-defined]
        for key, cfg in self.track_settings.items():  # type: ignore[attr-defined]
            source_raw = cfg.get("source_path")
            if not source_raw or key in row_map:
                continue
            src = Path(source_raw)
            if not src.exists() or not src.is_file():
                continue
            ogg = src if src.suffix.lower() == ".ogg" else (cache_root / key)
            status, detail = self._song_status_for_paths(src, ogg)
            row_map[key] = AudioTrackEntry(
                source=src, ogg=ogg, status=status, detail=detail
            )
        merged_rows = list(row_map.values())
        if prev_order_map:
            merged_rows.sort(
                key=lambda r: (
                    0 if r.ogg.name in prev_order_map else 1,
                    prev_order_map.get(r.ogg.name, 10**9),
                    r.source.name.lower(),
                )
            )
        all_keys = {r.ogg.name for r in merged_rows}
        if self.excluded_oggs:  # type: ignore[attr-defined]
            self.excluded_oggs = {k for k in self.excluded_oggs if k in all_keys}  # type: ignore[attr-defined]
        visible_rows = [
            {"source": r.source, "ogg": r.ogg, "status": r.status, "detail": r.detail}
            for r in merged_rows
            if r.ogg.name not in self.excluded_oggs  # type: ignore[attr-defined]
        ]
        self.track_rows = visible_rows  # type: ignore[attr-defined]
        for row in self.track_rows:  # type: ignore[attr-defined]
            key = row["ogg"].name
            if key not in self.track_settings:  # type: ignore[attr-defined]
                self.track_settings[key] = {  # type: ignore[attr-defined]
                    "cassette": True,
                    "vinyl": True,
                    "cover": None,
                    "b_side": None,
                    "display_name": None,
                    "vinyl_art_placement": self.global_vinyl_mask_var.get(),  # type: ignore[attr-defined]
                    "source_path": str(row["source"]),
                    "cached_ogg_path": str(row["ogg"]),
                }
            else:
                cfg = self.track_settings[key]  # type: ignore[attr-defined]
                cfg["source_path"] = str(row["source"])
                cfg["cached_ogg_path"] = str(row["ogg"])
                cover = cfg.get("cover")
                if cover and not Path(cover).exists():
                    cfg["cover"] = None
                b_side = cfg.get("b_side")
                if b_side and not Path(b_side).exists():
                    cfg["b_side"] = None
        self._redraw_tree()  # type: ignore[attr-defined]
        self.status_var.set(f"Loaded {len(self.track_rows)} songs")  # type: ignore[attr-defined]

    def _fuzzy_match(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        text: str,
        query: str,
    ) -> bool:
        t = (text or "").lower()
        q = (query or "").strip().lower()
        if not q:
            return True
        if q in t:
            return True
        pos = 0
        for ch in q:
            pos = t.find(ch, pos)
            if pos < 0:
                return False
            pos += 1
        return True

    def _visible_rows(self: "SimpleMoozicBuilderUI") -> list[dict]:  # type: ignore[misc]
        q = self.filter_var.get()  # type: ignore[attr-defined]
        if not q.strip():
            return list(self.track_rows)  # type: ignore[attr-defined]
        visible: list[dict] = []
        for row in self.track_rows:  # type: ignore[attr-defined]
            cfg = self.track_settings.get(row["ogg"].name, {})  # type: ignore[attr-defined]
            song = str(cfg.get("display_name") or row["source"].name)
            if self._fuzzy_match(song, q):
                visible.append(row)
        return visible

    def on_filter_change(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        _event=None,
    ) -> None:
        self._redraw_tree()  # type: ignore[attr-defined]

    def _selected_keys(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        fallback_row_id: str | None = None,
    ) -> list[str]:
        selected = list(self.tree.selection())  # type: ignore[attr-defined]
        if fallback_row_id and fallback_row_id not in selected:
            selected = [fallback_row_id]
        return selected

    def _redraw_tree(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        prev_selected = [iid for iid in self.tree.selection() if iid]  # type: ignore[attr-defined]
        for iid in self.tree.get_children():  # type: ignore[attr-defined]
            self.tree.delete(iid)  # type: ignore[attr-defined]
        seen_iids: set[str] = set()
        for i, row in enumerate(self._visible_rows()):
            key = row["ogg"].name
            if key in seen_iids:
                continue
            seen_iids.add(key)
            cfg = self.track_settings.get(key, {})  # type: ignore[attr-defined]
            song_label = str(
                cfg.get("display_name")
                or (row["ogg"].name if row["ogg"].exists() else row["source"].name)
            )
            cover = cfg.get("cover")
            if cover:
                cover_path = Path(cover)
                if self.poster_path and cover_path == self.poster_path:  # type: ignore[attr-defined]
                    cover_text = "(poster override)"
                else:
                    cover_text = cover_path.name
            else:
                cover_text = "(mod default)"
            b_side = cfg.get("b_side")
            b_side_text = Path(b_side).name if b_side else ""
            tag = "even" if i % 2 == 0 else "odd"
            self.tree.insert(  # type: ignore[attr-defined]
                "",
                "end",
                iid=key,
                values=(
                    row["ogg"].name if row["ogg"].exists() else row["source"].name,
                    "\U0001f50a",
                    row["status"],
                    "\u2713" if cfg.get("cassette") else "",
                    "\u2713" if cfg.get("vinyl") else "",
                    b_side_text,
                    cover_text,
                ),
                tags=(tag,),
            )
            self.tree.set(key, "source", song_label)  # type: ignore[attr-defined]
        if prev_selected:
            keep = [iid for iid in prev_selected if self.tree.exists(iid)]  # type: ignore[attr-defined]
            if keep:
                try:
                    self.tree.selection_set(keep)  # type: ignore[attr-defined]
                except Exception:
                    pass
        self._refresh_bulk_switches()

    def apply_global_vinyl_mask(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        value: str | None = None,
    ) -> None:
        mask = (value or self.global_vinyl_mask_var.get() or "inside").strip().lower()  # type: ignore[attr-defined]
        if mask not in ("inside", "outside"):
            mask = "inside"
        self.global_vinyl_mask_var.set(mask)  # type: ignore[attr-defined]
        self._refresh_global_vinyl_mask_button()
        for cfg in self.track_settings.values():  # type: ignore[attr-defined]
            cfg["vinyl_art_placement"] = mask
        self._redraw_tree()

    def toggle_global_vinyl_mask(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        cur = (self.global_vinyl_mask_var.get() or "inside").strip().lower()  # type: ignore[attr-defined]
        nxt = "outside" if cur == "inside" else "inside"
        self.apply_global_vinyl_mask(nxt)

    def _refresh_global_vinyl_mask_button(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        if not hasattr(self, "global_vinyl_mask_button"):
            return
        cur = (self.global_vinyl_mask_var.get() or "inside").strip().lower()  # type: ignore[attr-defined]
        label = "\u25c9 Outer" if cur == "outside" else "\u25cf Inner"
        self.global_vinyl_mask_button.configure(text=label)  # type: ignore[attr-defined]

    def sort_by_column(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        col: str,
    ) -> None:
        asc = not self.sort_state.get(col, True)  # type: ignore[attr-defined]
        self.sort_state[col] = asc  # type: ignore[attr-defined]

        def k(row: dict):
            key = row["ogg"].name
            cfg = self.track_settings.get(key, {})  # type: ignore[attr-defined]
            if col == "source":
                return row["source"].name.lower()
            if col == "status":
                return row["status"].lower()
            if col == "cassette":
                return 1 if cfg.get("cassette") else 0
            if col == "vinyl":
                return 1 if cfg.get("vinyl") else 0
            if col == "bside":
                return 1 if cfg.get("b_side") else 0
            if col == "cover":
                cover = cfg.get("cover")
                return Path(cover).name.lower() if cover else ""
            return row["source"].name.lower()

        self.track_rows.sort(key=k, reverse=not asc)  # type: ignore[attr-defined]
        self._redraw_tree()

    def bulk_set(  # type: ignore[misc]
        self: "SimpleMoozicBuilderUI",
        key: str,
        value: bool,
    ) -> None:
        for name in self.track_settings:  # type: ignore[attr-defined]
            self.track_settings[name][key] = value  # type: ignore[attr-defined]
            if key == "vinyl" and not value:
                self.track_settings[name]["vinyl_art_placement"] = (  # type: ignore[attr-defined]
                    self.global_vinyl_mask_var.get()  # type: ignore[attr-defined]
                )
        self._redraw_tree()

    def _refresh_bulk_switches(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        if not self.track_settings:  # type: ignore[attr-defined]
            return
        self.bulk_cassette_var.set(  # type: ignore[attr-defined]
            all(
                bool(cfg.get("cassette", False))
                for cfg in self.track_settings.values()  # type: ignore[attr-defined]
            )
        )
        self.bulk_vinyl_var.set(  # type: ignore[attr-defined]
            all(
                bool(cfg.get("vinyl", False))
                for cfg in self.track_settings.values()  # type: ignore[attr-defined]
            )
        )
