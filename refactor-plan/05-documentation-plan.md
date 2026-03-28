# Documentation Plan — Post-Refactor Maintenance & Expansion

## Purpose

Define all documentation deliverables needed so that a developer (human or agent) can maintain and expand Simple Moozic Builder after the refactoring is complete.

## Deliverables

### 1. Updated README.md

**Current state**: Exists but describes the monolithic structure.  
**Post-refactor**: Must reflect the new package layout.

**Required sections**:
- Project overview and purpose
- Quick start (install, run CLI, run GUI)
- Package structure overview (tree diagram)
- Development setup (venv, dependencies, running from source)
- Building with PyInstaller
- Contributing link

### 2. CONTRIBUTING.md (new)

**Required sections**:
- Development environment setup
- Project structure walkthrough (what each module does)
- Code standards:
  - Type hints on all public functions
  - Docstrings on all public functions and classes
  - No underscore-prefixed symbols in public API
  - `BuildConfig` for all build parameters (not `argparse.Namespace`)
- How to add a new media format (e.g., 8-track):
  1. Create `build/eighttrack.py`
  2. Add image compositing in `image/`
  3. Add PZ script generation in `pz/scripts.py`
  4. Register in `build/orchestrator.py`
  5. Add CLI arguments in `cli/parser.py`
  6. Add UI controls in `ui/`
- How to run tests
- How to build the distributable

### 3. Module-Level Docstrings

Every `__init__.py` and every module file gets a module-level docstring explaining:
- What this module is responsible for
- Key public functions/classes
- Dependencies on other modules

**Example**:
```python
"""Audio conversion pipeline.

Converts source audio files (MP3, WAV, FLAC, M4A, AAC, WMA) to OGG Vorbis
format for use in Project Zomboid music packs.

Backends (tried in order):
1. soundfile + numpy — pure Python, preferred
2. ffmpeg subprocess — fallback, requires ffmpeg on PATH

Public API:
    convert_single_audio_file(source, audio_dir) -> AudioTrackEntry
    create_song_from_sources(sources, audio_dir, name) -> AudioTrackEntry
    convert_audio_library(audio_dir, on_progress) -> list[AudioTrackEntry]

Dependencies:
    core.constants — AudioTrackEntry, AUDIO_SOURCE_EXTENSIONS
    core.paths — ensure
    audio.decode — _decode_to_pcm16
    audio.ffmpeg — _locate_ffmpeg
"""
```

### 4. Public API Docstrings

Every public function and class gets a docstring with:
- One-line summary
- Args with types and descriptions
- Returns with type and description
- Raises (if applicable)
- Example usage (for key functions)

**Example**:
```python
def build_mixed_from_config(
    config: BuildConfig,
    on_track: Callable[[BuildTrackEvent], None] | None = None,
) -> Path:
    """Build a complete music pack with cassette and/or vinyl formats.

    Orchestrates the full build pipeline: audio conversion, image compositing,
    PZ mod structure generation, and workshop metadata.

    Args:
        config: Typed build configuration. See BuildConfig for all fields.
        on_track: Optional callback invoked for each track processed.
            Receives a BuildTrackEvent with index, total, title, and thumbnail.

    Returns:
        Path to the output mod directory.

    Raises:
        SystemExit: If no OGG files found or required cover is missing.
        ValueError: If config has invalid field combinations.

    Example:
        >>> config = BuildConfig(
        ...     name="My Music Pack",
        ...     mod_id="MyMusicPack",
        ...     audio_dir=Path("./audio"),
        ...     out_dir=Path("./output"),
        ... )
        >>> output = build_mixed_from_config(config)
    """
```

### 5. Architecture Reference (inline)

**File**: `simple_moozic_builder/ARCHITECTURE.md`

**Contents**:
- Module dependency diagram (Mermaid)
- Data flow through the build pipeline
- Image compositing pipeline explanation (mask types, blend modes)
- PZ mod structure contract (what files go where and why)
- Audio backend fallback chain
- State file formats (.smbproj.json, .smbmix.json)

**Module dependency diagram**:
```mermaid
graph TD
    UI[ui/] --> BUILD[build/]
    CLI[cli/] --> BUILD
    BUILD --> AUDIO[audio/]
    BUILD --> IMAGE[image/]
    BUILD --> PZ[pz/]
    AUDIO --> CORE[core/]
    IMAGE --> CORE
    PZ --> CORE
    CLI --> CORE
    UI --> AUDIO
    UI --> IMAGE
```

### 6. State File Format Documentation

Document the JSON schemas for:

| File | Schema | Purpose |
|------|--------|---------|
| `.smbproj.json` | Project snapshot | Song list, settings, per-song overrides |
| `.smbmix.json` | Mix save | Mix source files, ordering, output name |
| `.smb_last_state.json` | Session state | Last window state for restore-on-launch |
| `.smb_recent.json` | Recent list | Paths to recently opened projects |
| `.smbmixmeta.json` | Mix metadata | Source files that compose a mix OGG |

Include examples of each format with annotated fields.

### 7. PyInstaller Build Notes

Document:
- Which files/dirs must be bundled as data
- How `app_root()` vs `bundled_resource_root()` work in frozen mode
- Asset path resolution chain
- Known platform-specific issues
- How to test a frozen build

## Documentation Standards

### Formatting
- Markdown for all docs
- Mermaid for diagrams (renders on GitHub)
- Code examples use actual project imports

### Maintenance Rules
- Module docstrings updated when module responsibility changes
- ARCHITECTURE.md updated when module dependencies change
- CONTRIBUTING.md updated when development workflow changes
- State file docs updated when JSON schema changes

### Coverage Checklist

| Item | Location | Owner |
|------|----------|-------|
| Project overview | README.md | TC-12 |
| Quick start | README.md | TC-12 |
| Package structure | README.md | TC-12 |
| Dev setup | CONTRIBUTING.md | TC-12 |
| Code standards | CONTRIBUTING.md | TC-12 |
| Adding new formats | CONTRIBUTING.md | TC-12 |
| Module docstrings | Each `*.py` | TC-02 through TC-09 |
| Public API docstrings | Each `*.py` | TC-02 through TC-09 |
| Architecture diagram | ARCHITECTURE.md | TC-12 |
| Data flow | ARCHITECTURE.md | TC-12 |
| State file schemas | ARCHITECTURE.md | TC-12 |
| PyInstaller notes | ARCHITECTURE.md | TC-12 |
