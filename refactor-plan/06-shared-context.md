# Shared Agent Context — Living Document

> **Purpose**: This document is injected as context into every delegated agent session.
> It provides the minimum viable context for an agent to work on any task card.
> Human readers should refer to the other planning documents instead.

## Project Identity

- **Name**: Simple Moozic Builder
- **Purpose**: Desktop tool (GUI + CLI) that builds music packs for the game Project Zomboid
- **Language**: Python 3.10+
- **GUI framework**: CustomTkinter (wraps tkinter)
- **Key libraries**: Pillow, miniaudio, soundfile, numpy
- **External tool**: ffmpeg/ffplay (optional, located at runtime)
- **Distribution**: PyInstaller frozen executable
- **Platform**: Windows primary, Linux/macOS source-mode

## Repository Root

```
simple_moozic_builder.py       # ORIGINAL — do NOT import from this after your module is extracted
simple_moozic_builder_ui.py    # ORIGINAL — do NOT import from this after UI is extracted
simple_moozic_builder/         # NEW package (target of refactoring)
├── core/                      # Constants, paths, sanitization, BuildConfig
├── audio/                     # Audio conversion, catalog, mix, ffmpeg
├── image/                     # Image compositing, effects, cover, overlay
├── pz/                        # Project Zomboid mod structure generation
├── build/                     # Build pipeline (cassette, vinyl, orchestrator)
├── cli/                       # CLI entry point and argument parsing
└── ui/                        # GUI application
assets/                        # Static build assets (templates, textures, models)
smb_icons/                     # UI icons
tests/                         # Test suite (created in TC-10)
refactor-plan/                 # This folder — planning docs
```

## Critical Rules

1. **Do NOT modify the original files** (`simple_moozic_builder.py`, `simple_moozic_builder_ui.py`) unless your task card explicitly says to
2. **Every function you move** must maintain its exact signature and behavior
3. **No underscore-prefixed symbols** in the public API of `simple_moozic_builder/__init__.py`
4. **Use `BuildConfig` dataclass** for all build parameters — not `argparse.Namespace`
5. **Imports between modules** must follow the dependency direction: `ui → build → {audio, image, pz} → core`
6. **Never import upward**: core must not import from audio, audio must not import from build, etc.
7. **Add type hints** to all new function signatures
8. **Add docstrings** to all public functions (one-line summary + Args/Returns)
9. **The application must remain functional** after each task card completes

## BuildConfig (replaces argparse.Namespace)

```python
@dataclass
class BuildConfig:
    name: str                    # Pack display name
    mod_id: str                  # PZ mod identifier
    audio_dir: Path              # Audio workspace root
    out_dir: Path                # Output directory
    include_cassette: bool = True
    include_vinyl: bool = False
    custom_cassettes: bool = False
    custom_vinyls: bool = False
    ordered_oggs: list[Path] = field(default_factory=list)
    song_display_names: dict[str, str] = field(default_factory=dict)
    song_b_sides: dict[str, str] = field(default_factory=dict)
    song_covers: dict[str, str] = field(default_factory=dict)
    cover: Path | None = None
    workshop_cover: Path | None = None
    vinyl_art_placement: str = "inside"
    author: str = "local-builder"
    parent_mod_id: str = "TrueMoozic"
    seed: int | None = None
```

## Public API Contract

These symbols MUST be importable from `simple_moozic_builder` after refactoring:

```python
from simple_moozic_builder import (
    BuildConfig,
    AudioTrackEntry,
    BuildTrackEvent,
    safe_song_stem,              # was _safe_song_stem
    app_root,
    bundled_resource_root,
    bootstrap_runtime_folders,
    audio_cache_root,
    ensure_audio_workspace,
    refresh_song_catalog,
    convert_single_audio_file,
    create_song_from_sources,
    locate_ffplay,
    build_mixed_from_config,
    build_mod_from_config,
    render_workshop_square_image,
    default_assets_root,
    default_audio_root,
    default_cover_root,
    default_output_root,
)
```

## Module Dependency Rules

```
Allowed:     core ← audio ← build → image
             core ← image   build → pz
             core ← pz      build → audio
             core ← cli ← build
             everything ← ui

Forbidden:   core → anything
             audio → build, image, pz
             image → build, audio, pz
             pz → build, audio, image
```

## How to Verify Your Work

After completing your task card:

1. **Import test**: `python -c "from simple_moozic_builder.<your_module> import <public_symbols>"`
2. **Original still works**: `python simple_moozic_builder.py --help` (until TC-11 removes it)
3. **No circular imports**: `python -c "import simple_moozic_builder"` — no ImportError
4. **Run tests**: `pytest tests/` (after TC-10 creates them)

## Naming Conventions

| Item | Convention | Example |
|------|-----------|---------|
| Modules | `snake_case.py` | `mod_layout.py` |
| Classes | `PascalCase` | `BuildConfig`, `AudioTrackEntry` |
| Public functions | `snake_case` | `build_cassette`, `safe_song_stem` |
| Private functions | `_snake_case` | `_decode_to_pcm16` |
| Constants | `UPPER_SNAKE_CASE` | `CASSETTE_TILE`, `AUDIO_FOLDER_NAME` |
| Test files | `test_<module>.py` | `test_sanitize.py` |
| Test functions | `test_<behavior>` | `test_safe_song_stem_empty` |

## Common Pitfalls

1. **`app_root()` in frozen mode**: Returns `sys.executable.parent`, not `__file__.parent`. Test both paths.
2. **`bundled_resource_root()`**: In PyInstaller, this is `sys._MEIPASS`. Assets must be resolved from here.
3. **Optional dependencies**: `numpy`, `soundfile`, `miniaudio` may be `None`. Always check before use.
4. **Unicode filenames**: `sanitize_id` strips diacritics via NFD decomposition. Song display names preserve unicode.
5. **Mix metadata**: `.smbmixmeta.json` files travel with OGG files. Must be copied alongside.
6. **PZ mod ID rules**: Only alphanumeric chars. Max 48 chars. Must be unique.
