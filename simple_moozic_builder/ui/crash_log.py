"""Crash logging utilities for the GUI application.

Writes human-readable crash logs when unhandled exceptions occur, and
optionally enables the CPython faulthandler for fatal signal crashes.

Public API:
    _write_crash_log(exc_type, exc_value, exc_traceback, context) -> Path
    _enable_fatal_fault_log() -> None
"""

from __future__ import annotations

import atexit
import faulthandler
import traceback
from datetime import datetime
from pathlib import Path

from ..core.paths import app_root

CRASH_LOG_FILENAME = "simple_moozic_builder_crash.log"
FATAL_LOG_FILENAME = "simple_moozic_builder_fatal.log"

_FAULT_HANDLER_STREAM = None


def _write_crash_log(
    exc_type,
    exc_value,
    exc_traceback,
    context: str = "Unhandled exception",
) -> Path:
    """Append a formatted exception to the crash log and return the path."""
    log_path = app_root() / CRASH_LOG_FILENAME
    lines = traceback.format_exception(exc_type, exc_value, exc_traceback)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with log_path.open("a", encoding="utf-8") as f:
        f.write(f"\n[{stamp}] {context}\n")
        f.writelines(lines)
    return log_path


def _enable_fatal_fault_log() -> None:
    """Enable CPython faulthandler writing to a persistent log file."""
    global _FAULT_HANDLER_STREAM
    if _FAULT_HANDLER_STREAM is not None:
        return
    log_path = app_root() / FATAL_LOG_FILENAME
    stream = log_path.open("a", encoding="utf-8")
    _FAULT_HANDLER_STREAM = stream
    faulthandler.enable(file=stream, all_threads=True)
    atexit.register(stream.close)
