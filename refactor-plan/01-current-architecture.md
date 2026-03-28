# Current Architecture — As-Is State

## Overview

Simple Moozic Builder is a Python desktop tool (GUI + CLI) that builds music packs for Project Zomboid. The entire application lives in two monolithic Python files at the repository root, with no package structure, no tests, and no separation of concerns.

## File Inventory

### Source Files

| File | Lines | Role |
|------|-------|------|
| `simple_moozic_builder.py` | 2,809 | Core build/export logic, CLI, audio conversion, image compositing, PZ mod generation |
| `simple_moozic_builder_ui.py` | 2,721 | Full GUI application (single class + helpers) |
| `requirements.txt` | 5 | Python dependencies |
| `SimpleMoozicBuilder.spec` | — | PyInstaller build specification |
| `setup_dev.ps1` / `setup_dev.sh` | — | Dev environment bootstrapping |

### Static Assets

```
assets/
├── models_X/          # FBX 3D models for PZ items
├── poster/            # Default poster/preview images
├── template/          # Cassette/vinyl mask, overlay, UV templates
└── textures/          # Icon and world item texture variants
smb_icons/             # UI icons (CassIcon24/32.png, VinylIcon24/32.png)
```

### Runtime Files (generated, not committed)

- `.smbproj.json` — Project save files
- `.smbmix.json` — Mix save files
- `.smb_last_state.json` — Session persistence
- `.smb_recent.json` — Recent project list
- `_ogg/` — Audio workspace (source + cache subdirs)
- `OUTPUT/` — Build output directory

## Dependencies

```
customtkinter>=5.2.2    # GUI framework (wraps tkinter)
Pillow>=10.4.0          # Image processing
miniaudio>=1.61         # Audio decoding/playback (optional)
soundfile>=0.13.1       # OGG encoding (optional)
numpy>=2.1.0            # PCM resampling (optional)
```

External tool: `ffmpeg` / `ffplay` (located at runtime, used as fallback)

## Module 1: `simple_moozic_builder.py` (2,809 lines)

### Responsibility Zones (by line range)

| Lines | Zone | Description |
|-------|------|-------------|
| 1–73 | Constants & imports | Module-level constants, optional imports with try/except |
| 74–234 | Utility functions | Path helpers, sanitization, ID generation, display names |
| 235–430 | Image utilities | Overlay fonts, text wrapping, mod name overlay, letterboxing |
| 431–650 | PZ mod structure | `build_mod_layout`, `write_mod_info`, `write_workshop`, Lua defs |
| 651–800 | Workshop text | Song line formatting, mix metadata, workshop description helpers |
| 801–1070 | Audio workspace | Source/cache roots, workspace bootstrap, song catalog refresh |
| 1071–1400 | Audio conversion | Library conversion, single file conversion, song creation/rename |
| 1401–1650 | Image compositing | Template masking, cover crop/letterbox, trapezoid warp, softlight blend, vinyl/cassette compositing |
| 1652–1926 | `build_cassette()` | Full cassette pack builder (~275 lines) |
| 1927–2324 | `build_vinyl()` | Full vinyl pack builder (~398 lines) |
| 2325–2558 | Config-driven builds | `default_*_root()`, `build_mod_from_config()`, `build_mixed_from_config()` |
| 2559–2809 | CLI | `parse_args()`, interactive prompts, `main()` |

### Key Data Types

```python
@dataclass
class AudioTrackEntry:
    source: Path
    ogg: Path
    status: str         # "ready", "needs_convert", "missing", etc.
    detail: str = ""

@dataclass
class BuildTrackEvent:
    index: int
    total: int
    title: str
    thumbnail: Optional[Path] = None
```

### Public API Surface (imported by UI)

```python
from simple_moozic_builder import (
    _safe_song_stem,          # PRIVATE — leaked across boundary
    AudioTrackEntry,
    BuildTrackEvent,
    audio_cache_root,
    app_root,
    bundled_resource_root,
    bootstrap_runtime_folders,
    build_mixed_from_config,
    convert_single_audio_file,
    create_song_from_sources,
    default_assets_root,
    default_audio_root,
    default_cover_root,
    default_output_root,
    locate_ffplay,
    render_workshop_square_image,
    refresh_song_catalog,
    ensure_audio_workspace,
)
```

**Issue**: `_safe_song_stem` is a private function (underscore prefix) imported directly by the UI module.

### Config Passing Pattern

Build functions accept an `argparse.Namespace` as a config bag:

```python
def build_cassette(args, on_track=None) -> Path:
    # Accesses: args.audio_dir, args.out_dir, args.mod_id, args.name,
    #           args.cover, args.custom_cassettes, args.seed,
    #           args.song_covers, args.song_b_sides, args.song_display_names,
    #           args.ordered_oggs, args.workshop_cover, args.author, ...
```

Fields are accessed via `getattr(args, "field", default)` throughout, meaning the interface is implicit and fragile.

## Module 2: `simple_moozic_builder_ui.py` (2,721 lines)

### Class Structure

One monolithic class: `SimpleMoozicBuilderUI(ctk.CTk)` with **~130 methods**.

Helper classes:
- `_MiniAudioPreviewHandle` — threaded audio playback
- `Tooltip` — hover tooltip widget

Standalone functions:
- `_write_crash_log()` — exception-to-file logging
- `_enable_fatal_fault_log()` — faulthandler setup

### Responsibility Zones (by method group)

| Method Group | Count | Description |
|-------------|-------|-------------|
| Layout/init | ~8 | `__init__`, `_build_layout`, `_build_menu_bar`, `_bind_shortcuts` |
| State/persistence | ~15 | Project save/load, recent projects, session state, snapshots |
| Song management | ~12 | Add/remove/move/rename songs, drag/sort, filter |
| Audio preview | ~8 | Start/stop preview, backend detection, preview handles |
| Build orchestration | ~8 | Preflight, config assembly, build_pack, progress callbacks |
| Tree/table UI | ~15 | Treeview drawing, selection, click handling, context menus |
| Mix Builder | ~25 | Entire popup dialog with its own file list, save/load, preview |
| Workshop copy | ~4 | Detect/resolve workshop dir, copy output |
| Misc UI | ~10 | Tooltips, icons, window management, vinyl mask toggle |

### Mix Builder Popup

The `open_song_builder_popup()` method (lines 1104–1585) is a **~480-line nested function** containing an entire sub-application with:
- Its own file list and treeview
- Drag/drop reordering
- Save/load (.smbmix.json)
- Audio preview
- Background worker thread for mix creation
- Progress pulse animation

All implemented as closures over the parent class.

## Architectural Problems

### 1. God-Files
Two files contain the entire application. Neither has a clear single responsibility.

### 2. No Package Structure
Everything is flat at the repo root. No `__init__.py`, no subpackages.

### 3. Leaked Private APIs
`_safe_song_stem` (underscore-prefixed) is imported by the UI. This couples internal implementation details across module boundaries.

### 4. Implicit Config Interface
`argparse.Namespace` is used as an untyped config bag. Build functions access ~20 fields via `getattr()` with no schema or validation.

### 5. Monolithic Build Functions
`build_cassette()` (275 lines) and `build_vinyl()` (398 lines) each handle:
- Audio file discovery and validation
- PZ mod structure creation
- PZ script/item/sound generation
- Lua music definition writing
- Image compositing (different per format)
- File copying and workshop output
- Progress callbacks

### 6. Duplicated Patterns
`build_cassette` and `build_vinyl` share ~60% of their logic (mod layout, mod info, workshop, audio copying, script generation) but implement it independently.

### 7. No Tests
Zero test files. No test framework configured. No CI.

### 8. Interleaved Concerns
The builder module mixes:
- Library code (audio conversion, image compositing)
- Application code (PZ-specific mod generation)
- CLI code (argparse, interactive prompts)
- Utility code (path helpers, sanitization)

### 9. Monolithic UI Class
One class with ~130 methods and ~480 lines of nested closures for the mix builder popup.
