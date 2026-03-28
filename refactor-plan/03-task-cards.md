# Task Cards — Decomposed Refactoring Work

## Execution Order

Tasks are ordered by dependency. Each task produces a working application.

```
TC-01 → TC-02 → TC-03 → TC-04 → TC-05 → TC-06 → TC-07 → TC-08 → TC-09 → TC-10 → TC-11 → TC-12
  ↓                                                                            ↑
  └──────────────── all non-UI tasks must complete before TC-09 ───────────────┘
```

## Notation

- **Agent**: The OpenCode agent persona to use for this task
- **Context**: Files the agent must read before starting
- **Produces**: Files created or modified by this task
- **Validates**: How to verify the task is done correctly
- **Depends on**: Tasks that must complete first
- **Est. tokens**: Approximate context budget (source files + instructions)

---

## TC-01: Create Package Skeleton

**Agent**: `backend-engineer-sub`  
**Depends on**: None  
**Est. context**: ~5K tokens  

### Objective
Create the target package directory structure with empty `__init__.py` files. Add a `py.typed` marker. Do NOT move any code yet.

### Steps
1. Create `simple_moozic_builder/` directory
2. Create all subdirectories: `core/`, `audio/`, `image/`, `pz/`, `build/`, `cli/`, `ui/`
3. Create empty `__init__.py` in every directory
4. Create `py.typed` marker file in package root
5. Verify the package is importable: `python -c "import simple_moozic_builder"`

### Produces
```
simple_moozic_builder/
├── __init__.py
├── __main__.py          # stub: from .cli.main import main; main()
├── py.typed
├── core/__init__.py
├── audio/__init__.py
├── image/__init__.py
├── pz/__init__.py
├── build/__init__.py
├── cli/__init__.py
└── ui/__init__.py
```

### Validates
- `python -c "import simple_moozic_builder"` succeeds
- Original `simple_moozic_builder.py` still works unchanged
- No file outside `simple_moozic_builder/` is modified

---

## TC-02: Extract Core Module (constants, paths, sanitize, config)

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-01  
**Est. context**: ~20K tokens (lines 1–234 of builder)  

### Objective
Move constants, path helpers, sanitization functions, and data classes into `core/`. Create the `BuildConfig` dataclass. Ensure backward compatibility via re-exports.

### Context Files
- `simple_moozic_builder.py` lines 1–234
- `refactor-plan/02-target-architecture.md` (BuildConfig specification)
- `refactor-plan/07-interface-map.md` (public API contract)

### Steps
1. Create `core/constants.py` — move all module-level constants (lines 51–73), `AudioTrackEntry`, `BuildTrackEvent`
2. Create `core/paths.py` — move `app_root`, `bundled_resource_root`, `ensure`, `bootstrap_runtime_folders`, `prune_empty_dirs`, `copy_file_if_exists`
3. Create `core/sanitize.py` — move `sanitize_id`, `unique_sanitize_id`, `safe_song_stem` (renamed from `_safe_song_stem`), `display_name_from_file`, `_pz_safe_display_text`, `_safe_audio_output_name`
4. Create `core/config.py` — new `BuildConfig` dataclass per target architecture spec
5. Update `core/__init__.py` with public re-exports
6. Add backward-compatibility aliases in the old module (temporary, removed in TC-11)

### Produces
- `simple_moozic_builder/core/constants.py`
- `simple_moozic_builder/core/paths.py`
- `simple_moozic_builder/core/sanitize.py`
- `simple_moozic_builder/core/config.py`
- `simple_moozic_builder/core/__init__.py` (re-exports)

### Validates
- `from simple_moozic_builder.core import BuildConfig, AudioTrackEntry, BuildTrackEvent`
- `from simple_moozic_builder.core.sanitize import safe_song_stem`
- `from simple_moozic_builder.core.paths import app_root, bundled_resource_root`
- All existing tests pass (once tests exist)
- Original two-file application still runs

---

## TC-03: Extract Audio Module

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-02  
**Est. context**: ~40K tokens (lines 746–1400 of builder)

### Objective
Move all audio-related code into `audio/`. This includes workspace management, song catalog, conversion pipeline, mix creation, and ffmpeg integration.

### Context Files
- `simple_moozic_builder.py` lines 746–1400
- `simple_moozic_builder/core/` (from TC-02)

### Steps
1. Create `audio/workspace.py` — `audio_source_root`, `audio_cache_root`, `ensure_audio_workspace`
2. Create `audio/catalog.py` — `refresh_song_catalog`, `collect_available_oggs`, `find_oggs`, `_collect_audio_sources`
3. Create `audio/decode.py` — `_decode_to_pcm16`, `_resample_pcm16`, `_audio_backend_mode`, `_soundfile_backend_ready`, `_audio_trace_enabled`, `_audio_trace`
4. Create `audio/convert.py` — `convert_audio_library`, `convert_single_audio_file`, `create_song_from_sources`, `rename_song_asset`, `_convert_with_soundfile`
5. Create `audio/mix.py` — `_create_mix_with_soundfile`, `_mix_meta_path`, `_write_mix_metadata`, `_read_mix_metadata`, `_copy_ogg_with_mix_meta`
6. Create `audio/ffmpeg.py` — `_locate_ffmpeg`, `locate_ffplay`, `_candidate_binary_paths`
7. Update `audio/__init__.py` with public re-exports

### Produces
- 6 new files in `simple_moozic_builder/audio/`

### Validates
- `from simple_moozic_builder.audio import refresh_song_catalog, convert_single_audio_file`
- Audio conversion unit tests pass (TC-10)
- Song catalog refresh works with sample audio files

---

## TC-04: Extract Image Module

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-02  
**Est. context**: ~35K tokens (lines 218–450, 1401–1650 of builder)

### Objective
Move all image processing code into `image/`. This includes compositing, effects, cover manipulation, overlay text, and workshop image rendering.

### Context Files
- `simple_moozic_builder.py` lines 218–450, 1401–1650
- `simple_moozic_builder/core/` (from TC-02)

### Steps
1. Create `image/compositing.py` — `detect_template_mask_and_bbox`, `compose_with_template`, `compose_item_album_with_skew`, `compose_record_with_mask_overlay`, `_red_key_dual_masks`
2. Create `image/effects.py` — `_apply_softlight_rgba`, `_clear_low_alpha_noise`, `_column_warp_trapezoid`, `_letterbox_square_image`
3. Create `image/cover.py` — `_cover_crop`, `_cover_letterbox`, `_cover_square_resize`, `_square_letterbox`, `_save_hr_cover`, `_resolve_cover_choice`, `_is_image_file`
4. Create `image/overlay.py` — `_load_overlay_font`, `_wrap_text`, `_apply_mod_name_overlay`
5. Create `image/workshop.py` — `render_workshop_square_image`, `write_workshop_images`
6. Update `image/__init__.py` with public re-exports

### Produces
- 5 new files in `simple_moozic_builder/image/`

### Validates
- `from simple_moozic_builder.image import render_workshop_square_image`
- Image compositing unit tests pass (TC-10)
- Workshop image generation produces identical output to current code

---

## TC-05: Extract PZ Module

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-02  
**Est. context**: ~25K tokens (lines 431–750 of builder)

### Objective
Move all Project Zomboid mod structure generation code into `pz/`.

### Context Files
- `simple_moozic_builder.py` lines 431–750
- `simple_moozic_builder/core/` (from TC-02)

### Steps
1. Create `pz/mod_layout.py` — `build_mod_layout`
2. Create `pz/mod_info.py` — `write_mod_info`, `standalone_core_defs_module_name`, `write_standalone_music_defs`
3. Create `pz/scripts.py` — Extract shared PZ script/item/sound generation from build_cassette/build_vinyl (prepare for TC-07)
4. Create `pz/lua.py` — Lua music definition writing helpers
5. Create `pz/workshop_txt.py` — `write_workshop`, `workshop_song_lines`, `_workshop_mix_table_lines`, `_workshop_mode_label`
6. Create `pz/bundle.py` — `bundle_standalone_redundancy`, `_collect_numbered_variants`, `_validate_contiguous_variant_pool`
7. Update `pz/__init__.py` with public re-exports

### Produces
- 6 new files in `simple_moozic_builder/pz/`

### Validates
- `from simple_moozic_builder.pz import build_mod_layout, write_mod_info`
- Mod layout generation produces identical directory structure
- Workshop.txt output matches current behavior

---

## TC-06: Extract Shared Build Pipeline

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-03, TC-04, TC-05  
**Est. context**: ~50K tokens (full build_cassette + build_vinyl + extracted modules)

### Objective
Analyze `build_cassette` and `build_vinyl` to extract the shared ~60% into `build/base.py`. This is the most architecturally significant task.

### Context Files
- `simple_moozic_builder.py` lines 1652–2324 (both build functions in full)
- All extracted modules from TC-02 through TC-05

### Steps
1. Diff `build_cassette` and `build_vinyl` to identify shared patterns
2. Create `build/base.py` with shared helpers:
   - `validate_oggs(config) -> list[Path]` — OGG discovery and validation
   - `prepare_mod_structure(config) -> dict[str, Path]` — layout + mod_info + workshop
   - `copy_audio_assets(oggs, paths, config)` — audio file copying + PZ script generation
   - `write_music_definitions(oggs, paths, config)` — Lua GlobalMusic mappings
3. Document which parts of each builder are format-specific vs shared

### Produces
- `simple_moozic_builder/build/base.py`
- Analysis document listing shared vs specific code for TC-07

### Validates
- Shared functions are callable with BuildConfig
- No standalone test yet — validated in TC-07 when builders are refactored

---

## TC-07: Refactor Build Cassette & Build Vinyl

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-06  
**Est. context**: ~60K tokens (build functions + base + all dependencies)

### Objective
Rewrite `build_cassette` and `build_vinyl` to use the shared pipeline from TC-06. Each should only contain format-specific logic (image compositing, format-specific scripts).

### Context Files
- `simple_moozic_builder.py` lines 1652–2558
- `simple_moozic_builder/build/base.py` (from TC-06)
- All extracted modules

### Steps
1. Create `build/cassette.py` — refactored `build_cassette` using shared pipeline
2. Create `build/vinyl.py` — refactored `build_vinyl` using shared pipeline
3. Create `build/orchestrator.py` — move `build_mod_from_config`, `build_mixed_from_config`
4. Ensure `build_mixed_from_config` calls the new module-based builders
5. Update `build/__init__.py` with public re-exports

### Produces
- `simple_moozic_builder/build/cassette.py`
- `simple_moozic_builder/build/vinyl.py`
- `simple_moozic_builder/build/orchestrator.py`

### Validates
- Full end-to-end build produces identical output directory structure
- Both cassette and vinyl builds work with sample audio
- `build_mixed_from_config` orchestration works
- Integration tests pass (TC-10)

---

## TC-08: Extract CLI Module

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-07  
**Est. context**: ~20K tokens (lines 2559–2809 of builder)

### Objective
Move CLI code into `cli/`. Wire up `__main__.py` entry point.

### Context Files
- `simple_moozic_builder.py` lines 2559–2809
- `simple_moozic_builder/build/orchestrator.py` (from TC-07)
- `simple_moozic_builder/core/config.py` (from TC-02)

### Steps
1. Create `cli/parser.py` — move `parse_args()`
2. Create `cli/interactive.py` — move `_prompt_path`, `_prompt_text`, `_parse_yes_no`, `_parse_vinyl_art_placement`
3. Create `cli/main.py` — move `main()`, adapt to use BuildConfig
4. Update `__main__.py` to call `cli.main.main()`
5. Verify `python -m simple_moozic_builder --help` works

### Produces
- `simple_moozic_builder/cli/parser.py`
- `simple_moozic_builder/cli/interactive.py`
- `simple_moozic_builder/cli/main.py`
- Updated `simple_moozic_builder/__main__.py`

### Validates
- `python -m simple_moozic_builder --help` shows argument help
- `python -m simple_moozic_builder --name Test --mod-id TestMod ...` produces a build
- All CLI arguments work identically to original

---

## TC-09: Decompose UI Module

**Agent**: `frontend-engineer-sub`  
**Depends on**: TC-02 through TC-08 (all non-UI tasks)  
**Est. context**: ~80K tokens (full UI file + all new modules)

### Objective
Split the monolithic `SimpleMoozicBuilderUI` class into focused component modules. Extract the Mix Builder popup from nested closures into a proper class.

### Context Files
- `simple_moozic_builder_ui.py` (full file)
- `simple_moozic_builder/` (all modules from prior tasks)
- `refactor-plan/02-target-architecture.md`

### Steps
1. Create `ui/crash_log.py` — move `_write_crash_log`, `_enable_fatal_fault_log`
2. Create `ui/tooltip.py` — move `Tooltip` class
3. Create `ui/icons.py` — extract `_load_ui_icon` and icon constants
4. Create `ui/audio_preview.py` — move `_MiniAudioPreviewHandle`, preview methods
5. Create `ui/project_state.py` — extract save/load, recent projects, session state
6. Create `ui/song_table.py` — extract treeview drawing, selection, click handling, context menus, inline rename
7. Create `ui/song_management.py` — extract add/remove/move/convert/filter song operations
8. Create `ui/mix_builder.py` — **critical**: extract the 480-line nested closure into a `MixBuilderDialog` class
9. Create `ui/build_panel.py` — extract preflight, config assembly, build_pack, progress, preview tiles
10. Create `ui/workshop_copy.py` — extract workshop dir detection and copy
11. Create `ui/app.py` — main window class that composes all components
12. Update imports in `ui/__init__.py`

### Produces
- 11 new files in `simple_moozic_builder/ui/`

### Validates
- GUI launches: `python -m simple_moozic_builder.ui`
- All user interactions work identically
- Project save/load round-trips correctly
- Mix Builder popup opens, builds mixes, saves/loads
- Audio preview plays/stops correctly
- Build pack produces correct output

### Notes
This is the largest task. If context is tight, split into two sub-tasks:
- **TC-09a**: Extract standalone components (crash_log, tooltip, icons, audio_preview, project_state)
- **TC-09b**: Extract interactive components (song_table, song_management, mix_builder, build_panel, workshop_copy, app)

---

## TC-10: Write Test Suite

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-02 through TC-08 (non-UI modules)  
**Est. context**: ~40K tokens

### Objective
Create a comprehensive test suite per the test plan (04-test-plan.md). Tests must pass against the refactored code.

### Context Files
- `refactor-plan/04-test-plan.md`
- All `simple_moozic_builder/` modules

### Steps
1. Add `pytest` and `pytest-cov` to dev dependencies
2. Create `tests/` directory with `conftest.py` (fixtures for temp dirs, sample audio, sample images)
3. Write unit tests for `core/` (sanitize, paths, config)
4. Write unit tests for `audio/` (catalog, convert, mix — with mocked ffmpeg)
5. Write unit tests for `image/` (compositing, effects, cover — with sample PNGs)
6. Write unit tests for `pz/` (mod_layout, mod_info, workshop_txt)
7. Write integration tests for `build/` (end-to-end cassette and vinyl builds)
8. Write CLI smoke tests
9. Configure `pyproject.toml` or `pytest.ini` for test discovery

### Produces
- `tests/` directory with full test suite
- Test configuration in project root
- Sample test fixtures (minimal audio files, test images)

### Validates
- `pytest` passes with 0 failures
- Coverage report shows >80% on non-UI modules
- Tests complete in <60 seconds

---

## TC-11: Cleanup and Backward Compatibility

**Agent**: `backend-engineer-sub`  
**Depends on**: TC-09, TC-10  
**Est. context**: ~30K tokens

### Objective
Remove the original monolithic files. Ensure all entry points work. Update PyInstaller spec.

### Steps
1. Remove `simple_moozic_builder.py` (original monolith)
2. Remove `simple_moozic_builder_ui.py` (original monolith)
3. Create compatibility shim at repo root if PyInstaller needs it
4. Update `SimpleMoozicBuilder.spec` for new package structure
5. Update `setup_dev.ps1` / `setup_dev.sh` if needed
6. Verify PyInstaller build succeeds (if environment available)
7. Run full test suite

### Produces
- Deleted original monolithic files
- Updated `SimpleMoozicBuilder.spec`
- Optional compatibility shim

### Validates
- `python -m simple_moozic_builder` (CLI) works
- `python -m simple_moozic_builder.ui` (GUI) works
- PyInstaller build succeeds (or spec is correct for CI to build)
- Full test suite passes

---

## TC-12: Write Post-Refactor Documentation

**Agent**: `general`  
**Depends on**: TC-11  
**Est. context**: ~30K tokens

### Objective
Write the documentation defined in `05-documentation-plan.md`.

### Steps
1. Update `README.md` with new project structure, development setup, and architecture overview
2. Create `CONTRIBUTING.md` with development workflow, code standards, and module guide
3. Add docstrings to all public functions and classes (if not already done in prior tasks)
4. Create `simple_moozic_builder/ARCHITECTURE.md` inline architecture reference

### Produces
- Updated `README.md`
- New `CONTRIBUTING.md`
- New `simple_moozic_builder/ARCHITECTURE.md`
- Docstrings throughout codebase

### Validates
- All public functions have docstrings
- README accurately describes current project structure
- A new developer can set up and contribute using only the documentation

---

## Summary Table

| Task | Title | Agent | Depends On | Est. Size |
|------|-------|-------|------------|-----------|
| TC-01 | Package Skeleton | `backend-engineer-sub` | — | XS |
| TC-02 | Extract Core | `backend-engineer-sub` | TC-01 | S |
| TC-03 | Extract Audio | `backend-engineer-sub` | TC-02 | M |
| TC-04 | Extract Image | `backend-engineer-sub` | TC-02 | M |
| TC-05 | Extract PZ | `backend-engineer-sub` | TC-02 | S |
| TC-06 | Shared Build Pipeline | `backend-engineer-sub` | TC-03,04,05 | M |
| TC-07 | Refactor Builders | `backend-engineer-sub` | TC-06 | L |
| TC-08 | Extract CLI | `backend-engineer-sub` | TC-07 | S |
| TC-09 | Decompose UI | `frontend-engineer-sub` | TC-02–08 | XL |
| TC-10 | Write Tests | `backend-engineer-sub` | TC-02–08 | L |
| TC-11 | Cleanup & Compat | `backend-engineer-sub` | TC-09,10 | S |
| TC-12 | Documentation | `general` | TC-11 | M |

### Parallelization Opportunities

```
TC-01 → TC-02 → ┬─ TC-03 ─┐
                 ├─ TC-04 ─┼─ TC-06 → TC-07 → TC-08 ─┬─ TC-09 ─┬─ TC-11 → TC-12
                 └─ TC-05 ─┘                           └─ TC-10 ─┘
```

- **TC-03, TC-04, TC-05** can run in parallel (independent module extractions)
- **TC-09 and TC-10** can run in parallel (UI decomposition and test writing)
