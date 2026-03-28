"""Tooltip widget for the Simple Moozic Builder GUI.

Displays a small floating label near the hovered widget with a brief delay
before hiding to prevent flickering.

Public API:
    Tooltip(widget, text)
"""

from __future__ import annotations

import tkinter as tk


class Tooltip:
    """Lightweight tooltip attached to any Tkinter widget."""

    _active: "Tooltip | None" = None

    def __init__(self, widget, text: str):
        self.widget = widget
        self.text = text
        self.tipwindow: tk.Toplevel | None = None
        self._hide_job: str | None = None
        self.widget.bind("<Enter>", self._show, add="+")
        self.widget.bind("<Motion>", self._move, add="+")
        self.widget.bind("<Leave>", self._hide, add="+")

    def _show(self, event=None) -> None:
        if self._hide_job is not None:
            try:
                self.widget.after_cancel(self._hide_job)
            except Exception:
                pass
            self._hide_job = None
        if Tooltip._active is not None and Tooltip._active is not self:
            Tooltip._active._hide_immediate()
        if self.tipwindow or not self.text:
            return
        x = (
            (event.x_root + 12)
            if event is not None
            else (self.widget.winfo_rootx() + 16)
        )
        y = (
            (event.y_root + 18)
            if event is not None
            else (self.widget.winfo_rooty() + self.widget.winfo_height() + 6)
        )
        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(
            tw,
            text=self.text,
            justify=tk.LEFT,
            background="#1f242c",
            foreground="#f0f4ff",
            relief=tk.SOLID,
            borderwidth=1,
            padx=6,
            pady=4,
        )
        label.pack()
        Tooltip._active = self

    def _move(self, event=None) -> None:
        if self.tipwindow is None or event is None:
            return
        x = event.x_root + 12
        y = event.y_root + 18
        self.tipwindow.wm_geometry(f"+{x}+{y}")

    def _hide(self, _event=None) -> None:
        if self._hide_job is not None:
            try:
                self.widget.after_cancel(self._hide_job)
            except Exception:
                pass
            self._hide_job = None

        def _hide_if_really_outside() -> None:
            self._hide_job = None
            if self.tipwindow is None:
                return
            x = self.widget.winfo_pointerx()
            y = self.widget.winfo_pointery()
            hovered = self.widget.winfo_containing(x, y)
            if hovered is not None and (
                hovered == self.widget or str(hovered).startswith(str(self.widget))
            ):
                return
            self._hide_immediate()

        self._hide_job = self.widget.after(60, _hide_if_really_outside)

    def _hide_immediate(self) -> None:
        if self._hide_job is not None:
            try:
                self.widget.after_cancel(self._hide_job)
            except Exception:
                pass
            self._hide_job = None
        if self.tipwindow is not None:
            self.tipwindow.destroy()
            self.tipwindow = None
        if Tooltip._active is self:
            Tooltip._active = None
