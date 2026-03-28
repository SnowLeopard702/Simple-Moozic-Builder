"""Workshop output mixin for SimpleMoozicBuilderUI.

Provides methods for opening the output folder and copying a built pack
to the Project Zomboid workshop directory.

Expected ``self`` attributes (set by SimpleMoozicBuilderUI.__init__):
    - final_output_dir: Path | None  — path set after a successful build
    - out_dir: Path  — default output directory
    - status_var: tk.StringVar  — status bar variable
    - workshop_dir_override: Path | None  — user-selected workshop dir override
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


class WorkshopOutputMixin:
    """Mixin providing output-folder access and workshop copy functionality.

    No ``__init__`` — all state must be initialised by the host class.
    """

    def open_output_folder(self) -> None:
        target = self.final_output_dir or self.out_dir  # type: ignore[attr-defined]
        target.mkdir(parents=True, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(str(target))
        elif sys.platform.startswith("darwin"):
            subprocess.Popen(["open", str(target)])
        else:  # Linux / Unix
            subprocess.Popen(["xdg-open", str(target)])

    def _detect_default_workshop_dir(self) -> Path | None:
        xdg_data = Path(
            os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")
        )
        candidates = [
            Path.home() / "Zomboid" / "Workshop",
            xdg_data / "Zomboid" / "Workshop",
        ]
        for c in candidates:
            if c.exists() and c.is_dir():
                return c
        return None

    def _resolve_workshop_dir(self) -> Path | None:
        if self.workshop_dir_override and self.workshop_dir_override.exists():  # type: ignore[attr-defined]
            return self.workshop_dir_override  # type: ignore[attr-defined]
        detected = self._detect_default_workshop_dir()
        if detected is not None and detected.exists():
            return detected

        shown = str(detected) if detected is not None else "<not found>"

        choose = messagebox.askyesno(
            "Workshop Folder Not Found",
            f"Default workshop folder was not found at:\n{shown}\n\nSelect a workshop folder manually?",
            parent=self,  # type: ignore[arg-type]
        )
        if not choose:
            return None
        initial_base = (
            detected.parent
            if (detected is not None and detected.parent.exists())
            else Path.home()
        )
        selected = filedialog.askdirectory(
            title="Select Zomboid Workshop Folder",
            initialdir=str(initial_base),
            parent=self,  # type: ignore[arg-type]
        )
        if not selected:
            return None
        chosen = Path(selected)
        self.workshop_dir_override = chosen  # type: ignore[attr-defined]
        return chosen

    def copy_to_workshop(self) -> None:
        source = self.final_output_dir  # type: ignore[attr-defined]
        if source is None or not source.exists():
            messagebox.showwarning(
                "Copy to Workshop",
                "Build a pack first so there is output to copy.",
                parent=self,  # type: ignore[arg-type]
            )
            return

        workshop_dir = self._resolve_workshop_dir()
        if workshop_dir is None:
            self.status_var.set("Copy to Workshop canceled")  # type: ignore[attr-defined]
            return
        workshop_dir.mkdir(parents=True, exist_ok=True)

        target = workshop_dir / source.name
        if target.exists():
            overwrite = messagebox.askyesno(
                "Overwrite Existing Mod",
                f"Workshop destination already exists:\n{target}\n\nOverwrite it?",
                parent=self,  # type: ignore[arg-type]
            )
            if not overwrite:
                self.status_var.set("Copy to Workshop canceled")  # type: ignore[attr-defined]
                return
            try:
                shutil.rmtree(target)
            except Exception as e:
                messagebox.showerror(
                    "Copy to Workshop",
                    f"Failed removing existing folder:\n{e}",
                    parent=self,  # type: ignore[arg-type]
                )
                return

        try:
            shutil.copytree(source, target)
            self.status_var.set(f"Copied to Workshop: {target}")  # type: ignore[attr-defined]
            try:
                if sys.platform.startswith("win"):
                    os.startfile(str(target))
                elif sys.platform.startswith("darwin"):
                    subprocess.Popen(["open", str(target)])
                else:
                    subprocess.Popen(["xdg-open", str(target)])
            except Exception:
                pass
        except Exception as e:
            messagebox.showerror("Copy to Workshop", str(e), parent=self)  # type: ignore[arg-type]
