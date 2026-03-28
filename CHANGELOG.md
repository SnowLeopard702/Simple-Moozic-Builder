# Changelog

All notable changes to Simple Moozic Builder are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

---

## [Unreleased] — UI layer decomposition

### Changed
- `simple_moozic_builder/ui/app.py` reduced from 2855 lines to 486 lines (composition root only)
- `SimpleMoozicBuilderUI` now composes behaviour through eight focused mixin/subclasses rather than a single monolithic class

### Added
- `ui/audio_preview_mixin.py` — `AudioPreviewMixin`: audio preview playback (6 methods)
- `ui/workshop_mixin.py` — `WorkshopOutputMixin`: output folder and workshop copy logic (4 methods)
- `ui/session_mixin.py` — `SessionPersistenceMixin`: save/load, recent projects, session state (20 methods)
- `ui/tree_events_mixin.py` — `TreeEventsMixin`: treeview interaction, inline rename, hover tips (14 methods)
- `ui/build_mixin.py` — `BuildPipelineMixin`: pack build, audio conversion, preview tiles (7 methods)
- `ui/mix_builder.py` — `MixBuilderPopup`: standalone `CTkToplevel` subclass extracted from inline closure
- `ui/layout_mixin.py` — `LayoutMixin`: full widget layout and menu bar construction
- `ui/song_table_mixin.py` — `SongTableMixin`: song catalog, treeview rendering, sort/filter/bulk ops (25 methods)
- `ui/constants.py` — module-level UI constants shared across mixin modules
- 11 new smoke tests in `tests/smoke/test_ui_composition.py` verifying mixin presence on composed class
- 96 new unit tests across mixin-specific test files (223 total, up from 127)

---

## [Unreleased] — package refactor

### Changed
- Deleted the 2809-line `simple_moozic_builder.py` monolith
- Extracted all logic into `simple_moozic_builder/` package with seven subpackages:
  - `core` — constants, paths, sanitization, config
  - `audio` — workspace, ffmpeg, decode, mix, convert, catalog
  - `image` — effects, compositing, cover, overlay, workshop assets
  - `build` — cassette builder, vinyl builder, orchestrator
  - `pz` — mod layout, mod info, workshop text, bundle
  - `cli` — argument parsing, interactive helpers, entry point
  - `ui` — app window, crash logging, tooltips, audio preview
- `simple_moozic_builder_ui.py` reduced to a ~40-line thin GUI launcher
- Added `python -m simple_moozic_builder` CLI entry point via `__main__.py`
- Top-level `__init__.py` exposes public API for library use

### Added
- 127-test suite across `tests/unit/`, `tests/integration/`, and `tests/smoke/`
- Real-data integration tests for FLAC → OGG → mod pipeline
- `setup_dev.sh` and `setup_dev.ps1` one-command contributor setup scripts
- `CONTRIBUTING.md` with full subpackage reference and platform setup instructions

---

## [0.2.1] — Unicode and build hardening

### Fixed
- Unicode track names no longer crash console logging during vinyl build summaries
- Non-Latin filenames now produce stable unique ASCII item IDs via hash-suffix
- Digit-only sanitized IDs from non-Latin filenames receive hash suffix to avoid collisions
- Inline rename commit deferred on focus loss for safer IME handling
- Packaged pill toggle icon loading fixed for frozen exe
- Pill icon path resolution hardened for frozen exe environment
- Song rename is now metadata-only; Unicode display-name overrides supported

---

## [0.2.0] — UI overhaul, iconized controls, and mix workshop metadata

### Added
- Iconized control bar with pill toggle icons
- Mix workshop metadata output in workshop description
- Dynamic picker memory for audio source selection

### Changed
- Output workflow simplified to `.ogg` only
- Mix Builder popup timer lifecycle hardened to avoid Tk callback race
- Standalone pack defs no longer override base `TCMusicDefinitions`

### Fixed
- Mix Builder popup lifecycle stabilized
- Crisp taskbar icon retained in runtime window icon handling

---

## [0.1.9] — miniaudio spike and Linux support

### Added
- Optional miniaudio preview backend with ffplay fallback
- soundfile + numpy OGG conversion backend (spike; off by default unless `SMB_SOUNDFILE_MIX=1`)
- Linux setup script and dual release packaging script
- Active preview backend shown in status text

### Fixed
- Packaged audio dependencies and release variant ffmpeg bundling
- Soundfile conversion writes stabilized
- Lite preview status simplified
- Create Mix error surfacing improved; fatal crash logging added
- Create Mix soundfile path stabilized

---

## [0.1.x] — initial public releases

### Added
- Initial public repository setup
- Cross-platform source-run support (Windows, Linux, macOS)
- Project Zomboid Build 42 TrueMoozic pack generation (cassette and vinyl)
- Workshop text and mod layout output
- Cover art pipeline with image effects and compositing
- One-command contributor setup (`setup_dev.sh`)
- ffplay/ffmpeg binary discovery for packaged app
- B-side track names in workshop song list output
- Stable audio output names shared across cassette and vinyl builders

### Fixed
- Workshop directory fallback when default path is missing
- Duplicate song key crashes in table refresh
- Source OGG files treated as ready without re-conversion
- Refresh deletion behavior, Ctrl shortcuts, and crash logging
- Debug version flag and capped build preview tiles
- Workshop description formatting with builder header and song list
