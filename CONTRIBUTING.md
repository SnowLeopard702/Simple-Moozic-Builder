# Contributing to Simple Moozic Builder

Thank you for your interest in contributing. This document covers how to get a working development environment, the project structure, and the conventions used in this codebase.

---

## Development Setup

**Requirements:** Python 3.12 or later, git.

**Linux / macOS:**

```bash
git clone https://github.com/Talhisattva/Simple-Moozic-Builder.git
cd Simple-Moozic-Builder
./setup_dev.sh
source .venv/bin/activate
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/Talhisattva/Simple-Moozic-Builder.git
cd Simple-Moozic-Builder
.\setup_dev.ps1
.\.venv\Scripts\Activate.ps1
```

The setup scripts create a `.venv`, upgrade pip, and install all dependencies from `requirements.txt`. No other steps are required.

**Tkinter (Linux / macOS from source):**

Tkinter is not always bundled with Python. If you see `ModuleNotFoundError: No module named '_tkinter'`:

- macOS (Homebrew): `brew install python-tk@3.14` (match your Python version)
- Debian / Ubuntu: `sudo apt install python3-tk`
- Fedora / RHEL: `sudo dnf install python3-tkinter`

**ffmpeg:**

Audio conversion requires `ffmpeg` on `PATH`. On Windows you can install it with:

```powershell
.\setup_dev.ps1 -InstallFfmpeg
```

On Linux / macOS use your system package manager.

---

## Running the Application

```bash
python simple_moozic_builder_ui.py
```

CLI (headless build):

```bash
python -m simple_moozic_builder --help
```

---

## Running Tests

```bash
python -m pytest
```

Tests live in `tests/` and are split into three categories:

| Directory | What it covers |
|-----------|---------------|
| `tests/unit/` | Pure logic: path resolution, sanitization, config parsing, mod file generation |
| `tests/integration/` | CLI subcommands and real-data audio pipeline (FLAC to OGG to mod output) |
| `tests/smoke/` | Import-time sanity checks for the package public API |

All 127 tests must pass before a pull request is merged. There are no skipped tests in CI.

---

## Project Structure

All application logic lives in the `simple_moozic_builder` package. The top-level `simple_moozic_builder_ui.py` is a thin launcher that only wires up crash-logging hooks and calls `mainloop()`.

```
simple_moozic_builder/
    core/
        constants.py        Shared dataclasses (AudioTrackEntry, BuildTrackEvent)
        paths.py            App-root and default directory resolution
        sanitize.py         Song name sanitization for safe filesystem and Lua identifiers
        config.py           Build configuration dataclass and validation
    audio/
        workspace.py        OGG cache directory management
        ffmpeg.py           ffmpeg/ffplay binary discovery and subprocess wrappers
        decode.py           Audio file decoding via soundfile or ffmpeg
        mix.py              Multi-file stitching (Mix Builder)
        convert.py          Source-to-OGG conversion pipeline
        catalog.py          Song catalog scanning and refresh
    image/
        effects.py          Image compositing primitives (resize, paste, alpha blend)
        compositing.py      Cover image assembly with mask application
        cover.py            Per-track cover resolution and rendering
        overlay.py          Text overlay rendering (poster name overlay)
        workshop.py         Workshop preview image generation
    build/
        cassette.py         Cassette item builder
        vinyl.py            Vinyl record item builder
        orchestrator.py     Top-level build coordinator (build_mixed_from_config)
    pz/
        mod_layout.py       Mod folder structure creation
        mod_info.py         mod.info file generation
        workshop_txt.py     workshop.txt generation
        bundle.py           Asset bundling for standalone packs
    cli/
        interactive.py      Interactive prompt helpers for headless wizard mode
        main.py             Argument parsing and CLI entry point
    ui/
        app.py              SimpleMoozicBuilderUI — the main application window
        tooltip.py          Lightweight Tkinter tooltip widget
        audio_preview.py    miniaudio-backed preview handle
        crash_log.py        Crash log and faulthandler setup
```

---

## Code Conventions

**Style:** The project does not enforce a linter config in CI at this time. Follow the style of the surrounding code. PEP 8 applies.

**Type annotations:** All public functions and methods use type annotations. New code should do the same.

**`from __future__ import annotations`:** Present at the top of every module. Keep it.

**Error handling:** The build pipeline raises `SystemExit` with a human-readable message on unrecoverable errors. The GUI catches these and surfaces them in a dialog. Do not use bare `except:` — use `except Exception:` at minimum and log or re-raise appropriately.

**Adding a new submodule:** Place it in the appropriate subpackage, export its public API from the subpackage `__init__.py`, and add unit tests in `tests/unit/`.

**GUI changes:** All GUI code lives in `simple_moozic_builder/ui/app.py`. The entry point `simple_moozic_builder_ui.py` must not grow beyond its current ~40 lines.

---

## Pull Requests

- Branch from the latest `main` (or the current feature branch if contributing to an in-progress feature).
- Keep commits focused. One logical change per commit.
- All tests must pass: `python -m pytest`.
- Update the `CHANGELOG.md` under an `Unreleased` section describing your change.
- Pull request descriptions should explain the why, not just the what.

---

## Reporting Issues

Open an issue on GitHub with:

- Operating system and Python version
- Steps to reproduce
- The contents of `simple_moozic_builder_crash.log` if an unhandled exception occurred (found in the application root directory)
