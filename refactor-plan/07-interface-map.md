# Interface & Dependency Map

## Purpose

This document defines the exact cross-module boundaries: what each module exports, what it imports, and the contracts between them. Agents must not violate these boundaries.

## Module Dependency Diagram

```mermaid
graph TD
    subgraph core["core/"]
        C_CONST[constants.py]
        C_PATHS[paths.py]
        C_SANIT[sanitize.py]
        C_CONFIG[config.py]
    end

    subgraph audio["audio/"]
        A_WS[workspace.py]
        A_CAT[catalog.py]
        A_CONV[convert.py]
        A_DEC[decode.py]
        A_MIX[mix.py]
        A_FF[ffmpeg.py]
    end

    subgraph image["image/"]
        I_COMP[compositing.py]
        I_EFF[effects.py]
        I_COV[cover.py]
        I_OVR[overlay.py]
        I_WS[workshop.py]
    end

    subgraph pz["pz/"]
        P_LAY[mod_layout.py]
        P_INF[mod_info.py]
        P_SCR[scripts.py]
        P_LUA[lua.py]
        P_WT[workshop_txt.py]
        P_BUN[bundle.py]
    end

    subgraph build["build/"]
        B_BASE[base.py]
        B_CASS[cassette.py]
        B_VINY[vinyl.py]
        B_ORCH[orchestrator.py]
    end

    subgraph cli["cli/"]
        CLI_P[parser.py]
        CLI_I[interactive.py]
        CLI_M[main.py]
    end

    subgraph ui["ui/"]
        UI_APP[app.py]
        UI_MIX[mix_builder.py]
        UI_SONG[song_table.py]
        UI_BUILD[build_panel.py]
    end

    %% Core has no inbound deps from within core (except config→constants)
    C_CONFIG --> C_CONST

    %% Audio → Core
    A_WS --> C_PATHS
    A_WS --> C_CONST
    A_CAT --> C_CONST
    A_CAT --> C_SANIT
    A_CAT --> A_WS
    A_CAT --> A_FF
    A_CONV --> A_DEC
    A_CONV --> A_FF
    A_CONV --> A_WS
    A_CONV --> C_CONST
    A_CONV --> C_SANIT
    A_MIX --> A_DEC
    A_DEC --> C_CONST

    %% Image → Core
    I_COMP --> C_PATHS
    I_COV --> C_PATHS
    I_OVR --> C_PATHS
    I_WS --> I_OVR
    I_WS --> I_COV

    %% PZ → Core
    P_LAY --> C_PATHS
    P_INF --> C_PATHS
    P_WT --> C_SANIT
    P_BUN --> C_PATHS
    P_BUN --> C_CONST
    P_SCR --> C_SANIT
    P_SCR --> C_CONST

    %% Build → Audio, Image, PZ, Core
    B_BASE --> C_CONFIG
    B_BASE --> A_CAT
    B_BASE --> P_LAY
    B_BASE --> P_INF
    B_BASE --> P_WT
    B_CASS --> B_BASE
    B_CASS --> I_COMP
    B_CASS --> I_COV
    B_CASS --> P_SCR
    B_VINY --> B_BASE
    B_VINY --> I_COMP
    B_VINY --> I_EFF
    B_VINY --> I_COV
    B_VINY --> P_SCR
    B_ORCH --> B_CASS
    B_ORCH --> B_VINY
    B_ORCH --> C_CONFIG

    %% CLI → Build, Core
    CLI_P --> C_CONFIG
    CLI_M --> B_ORCH
    CLI_M --> CLI_P
    CLI_M --> CLI_I

    %% UI → Everything
    UI_APP --> UI_SONG
    UI_APP --> UI_MIX
    UI_APP --> UI_BUILD
    UI_BUILD --> B_ORCH
    UI_SONG --> A_CAT
    UI_MIX --> A_MIX
```

## Module Export Tables

### core/constants.py

| Symbol | Type | Used By |
|--------|------|---------|
| `CASSETTE_TILE` | `str` | build/cassette, pz/scripts |
| `VINYL_TILE` | `str` | build/vinyl, pz/scripts |
| `CASSETTE_VARIANT_MIN` | `int` | build/cassette, pz/bundle |
| `CASSETTE_VARIANT_MAX` | `int` | build/cassette, pz/bundle |
| `VINYL_RECORD_VARIANT_MIN` | `int` | build/vinyl, pz/bundle |
| `VINYL_RECORD_VARIANT_MAX` | `int` | build/vinyl, pz/bundle |
| `VINYL_ALBUM_VARIANT_MIN` | `int` | build/vinyl, pz/bundle |
| `VINYL_ALBUM_VARIANT_MAX` | `int` | build/vinyl, pz/bundle |
| `AUDIO_FOLDER_NAME` | `str` | core/paths, audio/workspace |
| `AUDIO_CACHE_FOLDER_NAME` | `str` | audio/workspace |
| `AUDIO_SOURCE_EXTENSIONS` | `set[str]` | audio/catalog, audio/convert |
| `MIX_META_SUFFIX` | `str` | audio/mix |
| `AudioTrackEntry` | `dataclass` | audio/*, ui/*, build/* |
| `BuildTrackEvent` | `dataclass` | build/*, ui/* |

### core/paths.py

| Symbol | Type | Used By |
|--------|------|---------|
| `app_root()` | `-> Path` | everywhere |
| `bundled_resource_root()` | `-> Path` | image/*, pz/bundle |
| `ensure(path)` | `-> Path` | audio/workspace, pz/mod_layout |
| `write(path, text)` | `-> None` | pz/* |
| `copy_file_if_exists(src, dst)` | `-> bool` | pz/bundle, build/* |
| `prune_empty_dirs(root)` | `-> None` | build/* |
| `default_poster_root()` | `-> Path` | image/workshop, ui/* |
| `default_assets_root()` | `-> Path` | build/*, cli/*, ui/* |
| `default_audio_root()` | `-> Path` | cli/*, ui/* |
| `default_output_root()` | `-> Path` | cli/*, ui/* |
| `default_cover_root()` | `-> Path` | cli/*, ui/* |

### core/sanitize.py

| Symbol | Type | Used By |
|--------|------|---------|
| `safe_song_stem(name)` | `-> str` | audio/*, ui/* |
| `sanitize_id(value)` | `-> str` | audio/catalog, pz/scripts |
| `unique_sanitize_id(value, used)` | `-> str` | audio/catalog |
| `display_name_from_file(path)` | `-> str` | audio/catalog, ui/* |
| `_pz_safe_display_text(value)` | `-> str` | pz/workshop_txt, pz/scripts |
| `_safe_audio_output_name(key, side_b)` | `-> str` | build/cassette, build/vinyl |

### core/config.py

| Symbol | Type | Used By |
|--------|------|---------|
| `BuildConfig` | `dataclass` | build/*, cli/*, ui/* |

### audio/ (aggregated public API)

| Symbol | Source Module | Used By |
|--------|-------------|---------|
| `audio_source_root(dir)` | workspace | ui/* |
| `audio_cache_root(dir)` | workspace | ui/*, build/* |
| `ensure_audio_workspace(dir)` | workspace | ui/*, cli/* |
| `bootstrap_runtime_folders(base)` | workspace | cli/*, ui/* |
| `refresh_song_catalog(dir)` | catalog | ui/* |
| `collect_available_oggs(dir)` | catalog | build/* |
| `find_oggs(dir)` | catalog | build/cassette, build/vinyl |
| `convert_single_audio_file(src, dir)` | convert | ui/* |
| `create_song_from_sources(srcs, dir, name)` | convert | ui/* |
| `rename_song_asset(old, new, dir)` | convert | ui/* |
| `convert_audio_library(dir, cb)` | convert | ui/* |
| `locate_ffplay()` | ffmpeg | ui/* |
| `_read_mix_metadata(ogg)` | mix | build/*, pz/workshop_txt |
| `_copy_ogg_with_mix_meta(src, dst)` | mix | build/* |

### image/ (aggregated public API)

| Symbol | Source Module | Used By |
|--------|-------------|---------|
| `detect_template_mask_and_bbox(tmpl)` | compositing | build/cassette, build/vinyl |
| `compose_with_template(src, tmpl)` | compositing | build/cassette, build/vinyl |
| `compose_item_album_with_skew(src, tmpl)` | compositing | build/vinyl |
| `compose_record_with_mask_overlay(...)` | compositing | build/vinyl |
| `_apply_softlight_rgba(base, soft)` | effects | build/vinyl |
| `_clear_low_alpha_noise(img)` | effects | build/* |
| `_column_warp_trapezoid(src, bl, tr)` | effects | build/vinyl |
| `_cover_crop(src, w, h)` | cover | build/* |
| `_cover_letterbox(src, w, h)` | cover | build/* |
| `_cover_square_resize(src, w, h)` | cover | build/* |
| `_square_letterbox(src, size)` | cover | image/workshop |
| `render_workshop_square_image(src, size, name)` | workshop | build/*, ui/* |
| `write_workshop_images(paths, cover, name, ...)` | workshop | build/* |

### pz/ (aggregated public API)

| Symbol | Source Module | Used By |
|--------|-------------|---------|
| `build_mod_layout(dir, id)` | mod_layout | build/base |
| `write_mod_info(base, v42, name, id, parent, author)` | mod_info | build/base |
| `standalone_core_defs_module_name(id)` | mod_info | build/base |
| `write_standalone_music_defs(lua, id)` | mod_info | build/base |
| `write_workshop(root, name, songs)` | workshop_txt | build/base |
| `workshop_song_lines(oggs, bsides, names, modes)` | workshop_txt | build/base |
| `bundle_standalone_redundancy(paths, assets)` | bundle | build/base |

### build/ (aggregated public API)

| Symbol | Source Module | Used By |
|--------|-------------|---------|
| `build_cassette(config, on_track)` | cassette | orchestrator |
| `build_vinyl(config, on_track)` | vinyl | orchestrator |
| `build_mod_from_config(config, on_track)` | orchestrator | cli/main |
| `build_mixed_from_config(config, on_track)` | orchestrator | cli/main, ui/build_panel |

## Import Boundary Violations to Fix

These are current violations in the original code that the refactoring must correct:

| Violation | Current | Fix |
|-----------|---------|-----|
| Private symbol import | UI imports `_safe_song_stem` | Rename to `safe_song_stem`, export from core |
| Untyped config bag | `argparse.Namespace` passed to build functions | Replace with `BuildConfig` dataclass |
| Mixed concerns | CLI `_prompt_*` functions in library module | Move to `cli/interactive.py` |
| Duplicate logic | build_cassette and build_vinyl share ~60% code | Extract to `build/base.py` |

## Cross-Cutting Concerns

### Logging / Console Output
- `_safe_console_print()` in core/paths — used for Unicode-safe terminal output
- `_audio_trace()` in audio/decode — conditional debug tracing
- Post-refactor: Consider a unified logging approach, but this is out of scope for the refactor

### Error Handling
- Build functions raise `SystemExit` for user-facing errors
- This pattern should be preserved in the refactored code
- The CLI catches `SystemExit`; the UI catches exceptions and shows dialogs

### Optional Dependencies
```python
# Pattern used throughout — preserve in refactored code
try:
    import numpy as np
except Exception:
    np = None
```
Each module that uses an optional dep must do its own try/except import.
