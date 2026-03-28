# Target Architecture — To-Be State

## Design Goals

1. **Maintainability**: Each module has one clear responsibility
2. **Readability**: A developer can find relevant code in <30 seconds
3. **Expandability**: New media formats (e.g., 8-track) add files, not modify existing ones
4. **Testability**: Every non-UI module can be tested without a GUI
5. **Stability**: Existing CLI and GUI behavior is preserved exactly
6. **Build compatibility**: PyInstaller packaging continues to work

## Package Layout

```
simple_moozic_builder/
├── __init__.py              # Package root, version, top-level re-exports
├── __main__.py              # Entry point: python -m simple_moozic_builder
│
├── core/
│   ├── __init__.py
│   ├── config.py            # BuildConfig dataclass (replaces argparse.Namespace bag)
│   ├── constants.py         # All module-level constants
│   ├── paths.py             # app_root, bundled_resource_root, ensure, path helpers
│   └── sanitize.py          # sanitize_id, unique_sanitize_id, safe_song_stem, display_name_from_file
│
├── audio/
│   ├── __init__.py
│   ├── workspace.py         # audio_source_root, audio_cache_root, ensure_audio_workspace, bootstrap_runtime_folders
│   ├── catalog.py           # refresh_song_catalog, collect_available_oggs, find_oggs
│   ├── convert.py           # convert_audio_library, convert_single_audio_file, create_song_from_sources, rename_song_asset
│   ├── decode.py            # _decode_to_pcm16, _resample_pcm16, backend detection
│   ├── mix.py               # Mix/mixtape creation, mix metadata read/write
│   └── ffmpeg.py            # _locate_ffmpeg, locate_ffplay, ffmpeg subprocess wrappers
│
├── image/
│   ├── __init__.py
│   ├── compositing.py       # Template masking, compose_with_template, dual-mask compositing
│   ├── effects.py           # Softlight blend, trapezoid warp, alpha cleanup
│   ├── cover.py             # Cover crop, letterbox, square resize
│   ├── overlay.py           # Font loading, text wrapping, mod name overlay
│   └── workshop.py          # render_workshop_square_image, write_workshop_images
│
├── pz/
│   ├── __init__.py
│   ├── mod_layout.py        # build_mod_layout, directory structure creation
│   ├── mod_info.py          # write_mod_info, standalone_core_defs_module_name
│   ├── scripts.py           # PZ script/item/sound generation (shared logic extracted from build_*)
│   ├── lua.py               # Lua music definition writing
│   ├── workshop_txt.py      # write_workshop, workshop_song_lines, workshop description helpers
│   └── bundle.py            # bundle_standalone_redundancy, asset copying
│
├── build/
│   ├── __init__.py
│   ├── base.py              # Shared build pipeline (mod layout + info + workshop + audio copy)
│   ├── cassette.py          # build_cassette — cassette-specific image + script logic
│   ├── vinyl.py             # build_vinyl — vinyl-specific image + script logic
│   └── orchestrator.py      # build_mod_from_config, build_mixed_from_config
│
├── cli/
│   ├── __init__.py
│   ├── parser.py            # parse_args (argparse definition)
│   ├── interactive.py       # Interactive prompts (_prompt_path, _prompt_text)
│   └── main.py              # CLI main() entry point
│
└── ui/
    ├── __init__.py
    ├── app.py               # SimpleMoozicBuilderUI main class (layout, lifecycle, shortcuts)
    ├── song_table.py         # Song treeview: drawing, selection, click, drag, context menu
    ├── song_management.py    # Add/remove/move/rename/convert songs
    ├── mix_builder.py        # Mix Builder popup (extracted from nested closures)
    ├── audio_preview.py      # _MiniAudioPreviewHandle, preview start/stop, backend detection
    ├── build_panel.py        # Build orchestration UI: preflight, config, progress, preview tiles
    ├── project_state.py      # Save/load projects, recent list, session persistence
    ├── workshop_copy.py      # Workshop directory detection and copy
    ├── tooltip.py            # Tooltip class
    ├── icons.py              # Icon loading helpers
    └── crash_log.py          # Crash/fault logging
```

## Key Design Decisions

### 1. `BuildConfig` Dataclass Replaces `argparse.Namespace`

```python
# core/config.py
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

@dataclass
class BuildConfig:
    """Typed, validated configuration for a build run."""
    name: str
    mod_id: str
    audio_dir: Path
    out_dir: Path
    
    # Media type flags
    include_cassette: bool = True
    include_vinyl: bool = False
    custom_cassettes: bool = False
    custom_vinyls: bool = False
    
    # Audio
    ordered_oggs: list[Path] = field(default_factory=list)
    song_display_names: dict[str, str] = field(default_factory=dict)
    song_b_sides: dict[str, str] = field(default_factory=dict)
    song_covers: dict[str, str] = field(default_factory=dict)
    
    # Image
    cover: Optional[Path] = None
    workshop_cover: Optional[Path] = None
    vinyl_art_placement: str = "inside"
    
    # Identity
    author: str = "local-builder"
    parent_mod_id: str = "TrueMoozic"
    seed: Optional[int] = None
    
    # ... remaining fields with defaults
```

**Rationale**: Explicit fields with types replace implicit `getattr()` access. Validation can be added. IDE autocomplete works.

### 2. Shared Build Pipeline

The duplicated ~60% of `build_cassette`/`build_vinyl` is extracted into `build/base.py`:

```python
# build/base.py
def prepare_build(config: BuildConfig) -> tuple[dict[str, Path], list[Path]]:
    """Shared setup: validate OGGs, create mod layout, write mod_info, write workshop."""
    ...

def copy_audio_to_mod(oggs, paths, config) -> None:
    """Shared audio copying + PZ script generation."""
    ...
```

Each media-specific builder calls `prepare_build()`, then does its format-specific image compositing and script additions.

### 3. UI Decomposition Strategy

The monolithic `SimpleMoozicBuilderUI` is split into:
- **`app.py`**: Main window class, layout skeleton, lifecycle. Composes other components.
- **Component modules**: Each handles a specific UI concern (song table, mix builder, etc.)
- **Mix builder**: Extracted from nested closures into a proper class.

Components communicate via the main app instance (passed as reference) or via simple callback protocols.

### 4. Public API Contract

The package exposes a clean public API via `__init__.py`:

```python
# simple_moozic_builder/__init__.py
from .core.config import BuildConfig
from .core.sanitize import safe_song_stem  # renamed from _safe_song_stem
from .core.paths import app_root, bundled_resource_root
from .audio.workspace import (
    audio_cache_root, bootstrap_runtime_folders, ensure_audio_workspace
)
from .audio.catalog import refresh_song_catalog
from .audio.convert import convert_single_audio_file, create_song_from_sources
from .audio.ffmpeg import locate_ffplay
from .build.orchestrator import build_mixed_from_config, build_mod_from_config
from .image.workshop import render_workshop_square_image
from .core.config import BuildConfig
from .core.constants import AudioTrackEntry, BuildTrackEvent
```

**Rule**: Nothing with an underscore prefix is exported. `_safe_song_stem` becomes `safe_song_stem`.

### 5. Entry Points

- **CLI**: `python -m simple_moozic_builder` → `cli/main.py`
- **GUI**: `python -m simple_moozic_builder.ui` → `ui/app.py`
- **PyInstaller**: Updated `.spec` file points to new entry points
- **Library**: `from simple_moozic_builder import BuildConfig, build_mixed_from_config`

## Migration Strategy

The refactoring follows a strict order to minimize breakage:

1. **Create package skeleton** with empty `__init__.py` files
2. **Move constants and utilities** (zero behavior change)
3. **Move audio modules** (self-contained, no UI deps)
4. **Move image modules** (self-contained, no UI deps)
5. **Move PZ modules** (depends on core + image)
6. **Extract shared build pipeline** (depends on audio + image + PZ)
7. **Refactor build_cassette/build_vinyl** (depends on shared pipeline)
8. **Move CLI** (depends on build)
9. **Decompose UI** (depends on everything else being stable)
10. **Update PyInstaller spec** (final step)

Each step produces a working application that passes all tests.
