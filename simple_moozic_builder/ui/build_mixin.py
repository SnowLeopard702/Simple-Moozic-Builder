"""Build pipeline mixin for SimpleMoozicBuilderUI.

Provides the audio-conversion and mod-build orchestration methods:
``convert_audio``, ``_preflight``, ``_compute_generation_counts``,
``_build_config``, ``_pick_default_preview_asset``, ``_add_preview_tile``,
and ``build_pack``.

Expected ``self`` attributes (set by SimpleMoozicBuilderUI.__init__):
    - audio_dir_active: Path — currently active audio cache directory
    - track_rows: list[dict] — track row dicts with "ogg", "source", "status", "detail"
    - track_settings: dict — per-song settings keyed by ogg filename
    - status_var: tk.StringVar
    - preview_title_label: ctk.CTkLabel
    - build_progress_var: tk.DoubleVar
    - progress_bar: ctk.CTkProgressBar
    - preview_scroll: ctk.CTkScrollableFrame — container for build preview tiles
    - preview_images: list — holds CTkImage refs to prevent GC
    - preview_tile_overflow: bool — True once the preview tile cap has been shown
    - final_output_dir: Path | None
    - completion_var: tk.StringVar
    - mod_id_var: tk.StringVar
    - parent_mod_var: tk.StringVar
    - name_var: tk.StringVar
    - author_var: tk.StringVar
    - poster_path: Path | None
    - poster_add_name_var: tk.BooleanVar
    - assets_root: Path
    - out_dir: Path
    - global_vinyl_mask_var: tk.StringVar

    Methods expected on self (from other mixins or app.py):
    - _pick_active_audio_dir() -> Path  — from app.py
    - _redraw_tree()  — from app.py
    - refresh_songs()  — from app.py
    - update_idletasks()  — from Tk
"""

from __future__ import annotations

import random
from pathlib import Path
from tkinter import messagebox
from typing import TYPE_CHECKING

try:
    import customtkinter as ctk
except Exception:  # pragma: no cover
    ctk = None  # type: ignore[assignment]

from PIL import Image

from ..core.constants import BuildTrackEvent
from ..audio.convert import convert_single_audio_file
from ..build.orchestrator import build_mixed_from_config
from .constants import MAX_PREVIEW_TILES

if TYPE_CHECKING:
    pass


class BuildPipelineMixin:
    """Mixin providing audio conversion and mod-build orchestration.

    No ``__init__`` — all state must be initialised by the host class.
    """

    def convert_audio(self) -> bool:
        self.audio_dir_active = self._pick_active_audio_dir()  # type: ignore[attr-defined]
        all_rows = list(self.track_rows)  # type: ignore[attr-defined]
        total_sources = len(all_rows)

        if total_sources <= 0:
            self.status_var.set("No songs found to convert")  # type: ignore[attr-defined]
            return True

        self.preview_title_label.configure(text="Converting Songs (Please Wait)...")  # type: ignore[attr-defined]
        self.build_progress_var.set(0.0)  # type: ignore[attr-defined]
        self.status_var.set("Converting songs...")  # type: ignore[attr-defined]
        self.update_idletasks()  # type: ignore[attr-defined]

        processed = 0
        seen_sources: set[str] = set()

        def _on_progress(entry) -> None:
            nonlocal processed
            processed += 1
            src_resolved = str(entry.source.resolve()) if entry and entry.source else ""
            for row in self.track_rows:  # type: ignore[attr-defined]
                try:
                    if str(row["source"].resolve()) == src_resolved:
                        row["ogg"] = entry.ogg
                        row["status"] = entry.status
                        row["detail"] = entry.detail
                except Exception:
                    pass
            self._redraw_tree()  # type: ignore[attr-defined]
            self.build_progress_var.set(max(0.0, min(1.0, processed / total_sources)))  # type: ignore[attr-defined]
            self.status_var.set(f"Converting songs... ({processed}/{total_sources})")  # type: ignore[attr-defined]
            self.update_idletasks()  # type: ignore[attr-defined]

        try:
            for row in all_rows:
                src = row["source"]
                src_key = str(src.resolve())
                if src_key in seen_sources:
                    continue
                seen_sources.add(src_key)
                entry = convert_single_audio_file(
                    src,
                    self.audio_dir_active,
                    force=False,  # type: ignore[attr-defined]
                )
                _on_progress(entry)
        except SystemExit as e:
            messagebox.showerror("Audio Conversion Error", str(e))
            self.status_var.set("Conversion failed")  # type: ignore[attr-defined]
            return False
        except Exception as e:
            messagebox.showerror("Audio Conversion Error", str(e))
            self.status_var.set("Conversion failed")  # type: ignore[attr-defined]
            return False
        finally:
            self.preview_title_label.configure(text="Build Preview")  # type: ignore[attr-defined]

        self.refresh_songs()  # type: ignore[attr-defined]
        self.build_progress_var.set(1.0)  # type: ignore[attr-defined]
        self.status_var.set("Converting Complete")  # type: ignore[attr-defined]
        return True

    def _preflight(self) -> list[str]:
        errors: list[str] = []
        if not self.mod_id_var.get().strip():  # type: ignore[attr-defined]
            errors.append("Mod ID is required.")
        any_selected = any(
            cfg.get("cassette") or cfg.get("vinyl")
            for cfg in self.track_settings.values()  # type: ignore[attr-defined]
        )
        if not any_selected:
            errors.append("No songs selected for cassette or vinyl.")
        for cfg in self.track_settings.values():  # type: ignore[attr-defined]
            cover = cfg.get("cover")
            if cover and not Path(cover).exists():
                errors.append(f"Missing cover file: {cover}")
        return errors

    def _compute_generation_counts(self) -> tuple[int, int]:
        present_keys = {row["ogg"].name for row in self.track_rows}  # type: ignore[attr-defined]
        cassette_count = 0
        vinyl_count = 0
        for key, cfg in self.track_settings.items():  # type: ignore[attr-defined]
            if key not in present_keys:
                continue
            if bool(cfg.get("cassette")):
                cassette_count += 1
            if bool(cfg.get("vinyl")):
                vinyl_count += 1
        return cassette_count, vinyl_count

    def _build_config(self) -> dict:
        mod_id = self.mod_id_var.get().strip()  # type: ignore[attr-defined]
        parent_mod_id = self.parent_mod_var.get().strip()  # type: ignore[attr-defined]
        name = self.name_var.get().strip() or mod_id  # type: ignore[attr-defined]
        author = self.author_var.get().strip()  # type: ignore[attr-defined]
        workshop_cover = self.poster_path or (  # type: ignore[attr-defined]
            self.assets_root / "poster" / "poster.png"  # type: ignore[attr-defined]
        )
        global_mask = (self.global_vinyl_mask_var.get() or "inside").strip().lower()  # type: ignore[attr-defined]

        track_modes: dict[str, dict] = {}
        row_by_key = {row["ogg"].name: row for row in self.track_rows}  # type: ignore[attr-defined]
        for row in self.track_rows:  # type: ignore[attr-defined]
            ogg_name = row["ogg"].name
            cfg = self.track_settings.get(ogg_name)  # type: ignore[attr-defined]
            if cfg is None:
                continue
            row = row_by_key.get(ogg_name)
            if row is None:
                continue
            row_cfg = dict(cfg)
            if not row_cfg.get("cover"):
                row_cfg["cover"] = None
            b_side = row_cfg.get("b_side")
            if not b_side or not Path(b_side).exists():
                row_cfg["b_side"] = None
            row_cfg["vinyl_art_placement"] = global_mask
            row_cfg["source_path"] = str(row["source"])
            row_cfg["cached_ogg_path"] = str(row["ogg"])
            track_modes[ogg_name] = row_cfg

        return {
            "mod_id": mod_id,
            "name": name,
            "author": author,
            "audio_dir": self.audio_dir_active,  # type: ignore[attr-defined]
            "out_dir": self.out_dir,  # type: ignore[attr-defined]
            "assets_root": self.assets_root,  # type: ignore[attr-defined]
            "workshop_cover": workshop_cover,
            "add_name_to_poster": bool(self.poster_add_name_var.get()),  # type: ignore[attr-defined]
            "parent_mod_id": parent_mod_id,
            "standalone_bundle": not bool(parent_mod_id),
            "cover": None,
            "track_modes": track_modes,
        }

    def _pick_default_preview_asset(self, mode: str, song_title: str) -> Path | None:
        tex = self.assets_root / "textures" / "WorldItems"  # type: ignore[attr-defined]
        candidates: list[Path] = []
        mode_l = mode.lower()

        if mode_l == "vinyl":
            vinyl_dir = tex / "Vinyl"
            candidates = sorted(
                [p for p in vinyl_dir.glob("TCVinylrecord*.png") if p.is_file()]
            )
            if not candidates:
                candidates = sorted(
                    [p for p in vinyl_dir.glob("TMVinylrecord*.png") if p.is_file()]
                )
        elif mode_l == "cassette":
            cas_dir = tex / "Cassette"
            candidates = sorted(
                [
                    p
                    for p in cas_dir.glob("TCTape*.png")
                    if p.is_file() and p.name.lower() != "tctape_uv.png"
                ]
            )

        if not candidates:
            return None

        return random.choice(candidates)

    def _add_preview_tile(self, event: BuildTrackEvent) -> None:
        if str(self.progress_bar.cget("mode")) != "determinate":  # type: ignore[attr-defined]
            self.progress_bar.stop()  # type: ignore[attr-defined]
            self.progress_bar.configure(mode="determinate")  # type: ignore[attr-defined]
        if event.total > 0:
            self.build_progress_var.set(max(0.0, min(1.0, event.index / event.total)))  # type: ignore[attr-defined]
            self.status_var.set(f"Building {event.index}/{event.total}")  # type: ignore[attr-defined]

        if len(self.preview_images) >= MAX_PREVIEW_TILES:  # type: ignore[attr-defined]
            if not self.preview_tile_overflow:  # type: ignore[attr-defined]
                self.preview_tile_overflow = True  # type: ignore[attr-defined]
                tile = ctk.CTkFrame(self.preview_scroll)  # type: ignore[attr-defined]
                tile.pack(fill="x", padx=4, pady=4)
                ctk.CTkLabel(
                    tile,
                    text=f"Preview limited to first {MAX_PREVIEW_TILES} songs for stability.",
                    anchor="w",
                ).pack(side="left", fill="x", expand=True, padx=6, pady=6)
            self.update_idletasks()  # type: ignore[attr-defined]
            return

        tile = ctk.CTkFrame(self.preview_scroll)  # type: ignore[attr-defined]
        tile.pack(fill="x", padx=4, pady=4)

        img_label = ctk.CTkLabel(tile, text="Mod default", width=90)
        img_label.pack(side="left", padx=6, pady=6)

        raw_title = event.title
        mode = ""
        if raw_title.lower().startswith("[cassette] "):
            mode = "cassette"
        elif raw_title.lower().startswith("[vinyl] "):
            mode = "vinyl"

        thumb = (
            event.thumbnail if event.thumbnail and event.thumbnail.exists() else None
        )
        if thumb is None and mode:
            thumb = self._pick_default_preview_asset(mode, raw_title)

        if thumb and thumb.exists():
            try:
                with Image.open(thumb) as raw_im:
                    im = raw_im.convert("RGBA")
                im.thumbnail((84, 84))
                photo = ctk.CTkImage(light_image=im, dark_image=im, size=im.size)
                self.preview_images.append(photo)  # type: ignore[attr-defined]
                img_label.configure(text="", image=photo)
            except Exception:
                pass

        title = raw_title
        if title.lower().startswith("[cassette] "):
            title = title[len("[cassette] ") :]
        if title.lower().startswith("[vinyl] "):
            title = title[len("[vinyl] ") :]

        ctk.CTkLabel(tile, text=title, anchor="w").pack(
            side="left", fill="x", expand=True, padx=4
        )

        self.update_idletasks()  # type: ignore[attr-defined]

    def build_pack(self) -> None:
        self.audio_dir_active = self._pick_active_audio_dir()  # type: ignore[attr-defined]
        errors = self._preflight()
        if errors:
            messagebox.showerror("Preflight failed", "\n".join(errors))
            self.status_var.set("Preflight failed")  # type: ignore[attr-defined]
            return
        if not self.convert_audio():
            self.status_var.set("Build stopped: conversion failed")  # type: ignore[attr-defined]
            return

        for child in self.preview_scroll.winfo_children():  # type: ignore[attr-defined]
            child.destroy()
        self.preview_images.clear()  # type: ignore[attr-defined]
        self.preview_tile_overflow = False  # type: ignore[attr-defined]
        self.progress_bar.configure(mode="indeterminate")  # type: ignore[attr-defined]
        self.progress_bar.start()  # type: ignore[attr-defined]
        self.build_progress_var.set(0)  # type: ignore[attr-defined]
        self.status_var.set("Building (please wait)...")  # type: ignore[attr-defined]

        try:
            out = build_mixed_from_config(
                self._build_config(), on_track=self._add_preview_tile
            )
        except SystemExit as e:
            self.progress_bar.stop()  # type: ignore[attr-defined]
            self.progress_bar.configure(mode="determinate")  # type: ignore[attr-defined]
            messagebox.showerror("Build Error", str(e) or "Build stopped")
            self.status_var.set("Build failed")  # type: ignore[attr-defined]
            return
        except Exception as e:
            self.progress_bar.stop()  # type: ignore[attr-defined]
            self.progress_bar.configure(mode="determinate")  # type: ignore[attr-defined]
            messagebox.showerror("Build Error", str(e))
            self.status_var.set("Build failed")  # type: ignore[attr-defined]
            return

        self.progress_bar.stop()  # type: ignore[attr-defined]
        self.progress_bar.configure(mode="determinate")  # type: ignore[attr-defined]
        self.final_output_dir = out  # type: ignore[attr-defined]
        self.build_progress_var.set(1.0)  # type: ignore[attr-defined]
        cassette_count, vinyl_count = self._compute_generation_counts()
        self.completion_var.set(  # type: ignore[attr-defined]
            f"Cassettes \U0001f4fc - {cassette_count}    Vinyls \U0001f4bf - {vinyl_count}"
        )
        self.status_var.set(f"Build complete: {out}")  # type: ignore[attr-defined]
