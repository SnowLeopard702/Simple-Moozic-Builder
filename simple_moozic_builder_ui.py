#!/usr/bin/env python3
"""Thin GUI launcher for Simple Moozic Builder.

This script is the entry point used by PyInstaller (SimpleMoozicBuilder.spec)
and by ``python simple_moozic_builder_ui.py`` during development.  All
application logic lives in the ``simple_moozic_builder`` package; this file
only wires up crash-logging hooks and starts the Tk main-loop.
"""

from __future__ import annotations

import sys
import threading

from simple_moozic_builder.ui import SimpleMoozicBuilderUI
from simple_moozic_builder.ui.crash_log import (
    _enable_fatal_fault_log,
    _write_crash_log,
)

if __name__ == "__main__":
    _enable_fatal_fault_log()

    def _global_excepthook(exc_type, exc_value, exc_traceback):
        _write_crash_log(exc_type, exc_value, exc_traceback, context="Global exception")
        sys.__excepthook__(exc_type, exc_value, exc_traceback)

    sys.excepthook = _global_excepthook
    if hasattr(threading, "excepthook"):

        def _thread_excepthook(args):
            _write_crash_log(
                args.exc_type,
                args.exc_value,
                args.exc_traceback,
                context=f"Thread exception: {args.thread.name}",
            )

        threading.excepthook = _thread_excepthook

    app = SimpleMoozicBuilderUI()
    app.mainloop()
