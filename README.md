<img width="300" height="300" alt="Simple Moozic Builder logo" src="https://github.com/user-attachments/assets/336ac86c-2487-4efa-9e06-8355abb2d7e6" />

## Simple Moozic Builder

A cross-platform tool for building TrueMoozic music packs for Project Zomboid Build 42.

Windows is the primary packaged release target. Running from source is supported on Windows, Linux, and macOS.

---

## What This Tool Is For

Use this to build a companion mod that adds cassette and vinyl media items mapped to real audio files.

Output includes:

- Cassette and vinyl record items
- Music definition Lua files
- Script, model, and texture references
- `mod.info` and `workshop.txt` scaffolding
- Workshop-ready mod folder structure

The tool handles the full pipeline: audio conversion, cover image compositing, mod file generation, and optional workshop copy.

---

## Requirements

- Python 3.12 or later (not required when using a packaged release EXE)
- [ffmpeg](https://ffmpeg.org/) on `PATH` for audio conversion (or bundled with the release)
- Project Zomboid Build 42
- A parent mod installed if your pack depends on one (example: `TrueMoozicTali`). Leave the Parent Mod field blank to package all dependent assets in the output.

Python dependencies are listed in `requirements.txt` and installed automatically by the setup scripts.

---

## Setup (from source)

**Windows (PowerShell):**

```powershell
.\setup_dev.ps1
```

With ffmpeg installed via winget at the same time:

```powershell
.\setup_dev.ps1 -InstallFfmpeg
```

**Linux / macOS:**

```bash
./setup_dev.sh
```

Both scripts create a `.venv`, upgrade pip, and install `requirements.txt`.

After setup, activate the environment and launch:

```bash
source .venv/bin/activate          # Linux / macOS
# or
.\.venv\Scripts\Activate.ps1       # Windows

python simple_moozic_builder_ui.py
```

---

## Quick Start

1. Launch the application (`simple_moozic_builder_ui.py` or the release EXE).
2. Set your Mod ID, name, author, and poster image.
3. Set the `.ogg Output` folder (where converted audio is written).
4. Add songs from local files using the `+` button.
5. Toggle cassette and vinyl output per track. Use the bulk switches to toggle all at once.
6. Optionally assign a B-side or per-song cover image.
7. Click **Build**.
8. Use **Open Output Folder** or **Copy to Workshop** to deploy.

---

## Main Workflow

### Project Metadata

- **Mod ID** - identifier and output folder name (example: `TM_MyPack`)
- **Parent Mod** - dependency mod ID; leave blank for a standalone bundle
- **Name** - display name shown in the mod manager
- **Author** - comma-separated author list written to `mod.info`
- **Poster** - workshop preview image; optionally overlaid with the pack name

### Song Table

Each row represents one audio file. Per-track options:

| Column | Description |
|--------|-------------|
| Song | Display name (double-click to rename) |
| Status | Conversion state: ready, stale, or needs convert |
| Cass | Include as a cassette item |
| Vinyl | Include as a vinyl record item |
| B-Side | Optional second audio track on the same item |
| Item Image | Per-song cover override |

### Cover Pipeline

<img width="150" alt="cover example 1" src="https://i.imgur.com/LyCox1l.png" /> <img width="150" alt="cover example 2" src="https://i.imgur.com/tyHVIio.png" />

- **Poster override** - composites your poster image onto all items
- **Mod default** - uses random base textures from the parent mod
- **Vinyl mask** - inner or outer placement toggle (applies globally)
- High-resolution texture export up to 2048x2048 for inspecting covers

### Mix Builder

The **Create Mix** popup lets you stitch multiple source files into a single audio track before building. The resulting mix is added to the song table like any other file.

### Audio Conversion

Source files (MP3, FLAC, WAV, M4A, AAC, WMA) are converted to OGG before building. Conversion is triggered automatically at build time or manually with the convert button.

The conversion backend is configurable via environment variable:

| Value | Behaviour |
|-------|-----------|
| `auto` (default) | Prefer `soundfile` if installed, fall back to `ffmpeg` |
| `soundfile` | Force `soundfile` (fails fast if unavailable) |
| `ffmpeg` | Force `ffmpeg` |

```bash
SMB_AUDIO_BACKEND=ffmpeg python simple_moozic_builder_ui.py
```

### Preview Playback

Per-row audio preview uses `miniaudio` when installed, with `ffplay` as the fallback. Override with:

```bash
SMB_PREVIEW_BACKEND=ffplay python simple_moozic_builder_ui.py
```

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+S` | Save project |
| `Ctrl+O` | Load project |
| `Ctrl+A` | Select all songs in table |
| `Delete` | Remove selected songs |

---

## CLI

A headless build interface is available for scripted workflows:

```bash
python -m simple_moozic_builder --help
```

Subcommands: `cassette`, `vinyl`. Run `--help` on each for full argument reference.

---

## Repo Layout

```
simple_moozic_builder/          Core package
    core/                       Constants, path resolution, sanitization, config
    audio/                      Workspace management, conversion, mixing, catalog
    image/                      Cover compositing, masking, workshop image rendering
    build/                      Cassette builder, vinyl builder, build orchestrator
    pz/                         Mod layout, mod.info, workshop.txt, bundle writer
    cli/                        Argument parsing and headless entry point
    ui/                         GUI application (app, tooltip, audio preview, crash log)

simple_moozic_builder_ui.py     Thin GUI launcher (entry point for PyInstaller)
SimpleMoozicBuilder.spec        PyInstaller build spec
setup_dev.sh                    One-command dev setup (Linux / macOS)
setup_dev.ps1                   One-command dev setup (Windows)
requirements.txt                Python dependencies
assets/                         Masks, templates, and base textures
smb_icons/                      UI icon assets
tests/                          Pytest test suite (127 tests)
```

---

## Running Tests

```bash
source .venv/bin/activate
python -m pytest
```

---

## License

MIT. See `LICENSE`.
