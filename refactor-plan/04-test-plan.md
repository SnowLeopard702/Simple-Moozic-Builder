# Test Plan — Post-Refactor Production Correctness

## Testing Strategy

### Principles
1. **No UI tests initially** — GUI testing is fragile and low-ROI for a refactor. Validate UI manually.
2. **Golden output comparison** — Capture current output as "golden" fixtures, compare post-refactor output.
3. **Mocked externals** — ffmpeg, file system heavy operations, and audio playback are mocked.
4. **Real Pillow operations** — Image compositing tests use real PIL operations on small test images.
5. **Fast by default** — Full suite <60 seconds. No network, no large files.

### Framework
- `pytest` for test runner
- `pytest-cov` for coverage reporting
- `pytest-tmp-files` or built-in `tmp_path` for temp directory fixtures
- No additional test dependencies beyond what's already in requirements.txt

## Test Directory Structure

```
tests/
├── conftest.py              # Shared fixtures
├── fixtures/
│   ├── audio/               # Minimal .ogg test files (~1 second silence)
│   ├── images/              # Small test PNGs (64x64)
│   ├── templates/           # Minimal cassette/vinyl template copies
│   └── golden/              # Expected output snapshots
│
├── unit/
│   ├── test_constants.py
│   ├── test_sanitize.py
│   ├── test_paths.py
│   ├── test_config.py
│   ├── test_audio_workspace.py
│   ├── test_audio_catalog.py
│   ├── test_audio_convert.py
│   ├── test_audio_mix.py
│   ├── test_audio_ffmpeg.py
│   ├── test_image_compositing.py
│   ├── test_image_effects.py
│   ├── test_image_cover.py
│   ├── test_image_overlay.py
│   ├── test_pz_mod_layout.py
│   ├── test_pz_mod_info.py
│   ├── test_pz_scripts.py
│   ├── test_pz_workshop_txt.py
│   └── test_pz_bundle.py
│
├── integration/
│   ├── test_build_cassette.py
│   ├── test_build_vinyl.py
│   ├── test_build_mixed.py
│   └── test_cli.py
│
└── smoke/
    └── test_import.py       # Verify all public imports work
```

## Shared Fixtures (`conftest.py`)

```python
@pytest.fixture
def tmp_audio_dir(tmp_path):
    """Create a temporary audio workspace with source/ and cache/ dirs."""

@pytest.fixture
def sample_ogg(tmp_audio_dir):
    """Create a minimal 1-second silent .ogg file."""

@pytest.fixture
def sample_cover(tmp_path):
    """Create a 256x256 solid-color PNG."""

@pytest.fixture
def sample_template(tmp_path):
    """Create a minimal cassette/vinyl template PNG with magenta key region."""

@pytest.fixture
def minimal_build_config(tmp_path, sample_ogg):
    """Return a BuildConfig with all required fields for a test build."""

@pytest.fixture
def assets_root(tmp_path):
    """Create a minimal assets directory with template/texture/model stubs."""
```

## Unit Test Specifications

### core/sanitize.py

| Test | Input | Expected |
|------|-------|----------|
| `test_safe_song_stem_normal` | `"My Song"` | `"My Song"` |
| `test_safe_song_stem_empty` | `""` | `"New Song"` |
| `test_safe_song_stem_special_chars` | `"Song: <remix>/version"` | `"Song remix version"` (illegal chars stripped) |
| `test_safe_song_stem_trailing_dot` | `"Song..."` | `"Song"` |
| `test_sanitize_id_unicode` | `"Ünïcödé Sóng"` | `"UnicodeSong"` (NFD decompose, strip combiners) |
| `test_sanitize_id_empty` | `""` | `"Track"` |
| `test_sanitize_id_truncate` | 60-char input | 48-char output |
| `test_unique_sanitize_id_collision` | `"Song"` with `{"Song"}` in used | `"Song_<hash>"` |
| `test_pz_safe_display_text` | `"Song, with comma"` | Comma handling verified |

### core/paths.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_app_root_source` | Not frozen | `Path(__file__).parent` equivalent |
| `test_ensure_creates_dir` | Dir doesn't exist | Dir created, path returned |
| `test_ensure_exists` | Dir exists | No error, path returned |
| `test_bootstrap_runtime_folders` | Base dir given | Returns dict with root/audio/audio_cache/output keys |
| `test_prune_empty_dirs` | Nested empty dirs | All empty dirs removed |
| `test_copy_file_if_exists_present` | Source exists | File copied, returns True |
| `test_copy_file_if_exists_missing` | Source missing | Returns False |

### core/config.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_build_config_defaults` | Minimal args | Default values populated |
| `test_build_config_from_namespace` | argparse.Namespace | Correct field mapping |
| `test_build_config_required_fields` | Missing name | TypeError/ValueError |

### audio/workspace.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_audio_source_root` | Audio dir given | `audio_dir/source` or equivalent |
| `test_audio_cache_root` | Audio dir given | `audio_dir/cache` or equivalent |
| `test_ensure_audio_workspace` | Empty dir | Both source and cache created |

### audio/catalog.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_refresh_song_catalog_empty` | No audio files | Empty list |
| `test_refresh_song_catalog_with_ogg` | One .ogg present | One AudioTrackEntry with status "ready" |
| `test_refresh_song_catalog_needs_convert` | One .mp3, no .ogg | AudioTrackEntry with "needs_convert" |
| `test_collect_available_oggs` | Mix of files | Only .ogg paths returned |

### audio/convert.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_convert_single_audio_file_ogg` | Already .ogg | Copied to cache, status "ready" |
| `test_convert_single_audio_file_mp3` | .mp3 with ffmpeg | Converted to .ogg (mocked) |
| `test_create_song_from_sources` | Multiple source files | Single .ogg created |
| `test_rename_song_asset` | Old name → new name | Files renamed, references updated |

### audio/ffmpeg.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_locate_ffmpeg_found` | ffmpeg on PATH | Path string returned |
| `test_locate_ffmpeg_missing` | ffmpeg not on PATH | None returned |
| `test_candidate_binary_paths` | Various platforms | Platform-appropriate paths |

### image/compositing.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_detect_template_mask_magenta` | Template with magenta region | Correct bbox returned |
| `test_compose_with_template` | Source + template | Composited image correct size |
| `test_compose_item_album_with_skew` | Source + template | Skewed output correct dimensions |

### image/effects.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_softlight_blend` | Two RGBA images | Blended result non-null |
| `test_trapezoid_warp` | Image + pixel offsets | Output correct dimensions |
| `test_clear_low_alpha_noise` | Image with low-alpha pixels | Those pixels become transparent |

### image/cover.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_cover_crop` | 400x300 → 256x256 | Center-cropped, correct size |
| `test_cover_letterbox` | 400x300 → 256x256 | Letterboxed, correct size |
| `test_square_letterbox` | Any aspect → square | Square output |

### pz/mod_layout.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_build_mod_layout` | out_dir + mod_id | All expected subdirectories created |
| `test_build_mod_layout_paths` | — | Returns dict with correct keys |

### pz/mod_info.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_write_mod_info` | Standard args | mod.info file with correct content |
| `test_standalone_core_defs_module_name` | mod_id | Correct Lua module name |

### pz/workshop_txt.py

| Test | Condition | Expected |
|------|-----------|----------|
| `test_write_workshop` | name + songs | workshop.txt with correct format |
| `test_workshop_song_lines` | Song list + metadata | Correct formatted lines |
| `test_workshop_mode_label` | Various flag combos | Correct labels |

## Integration Test Specifications

### test_build_cassette.py

```
Given: 3 minimal .ogg files, a cover image, and a valid BuildConfig
When: build_cassette(config) is called
Then:
  - Output directory contains correct PZ mod structure
  - mod.info exists with correct mod_id and name
  - workshop.txt exists with all 3 songs listed
  - Audio files are copied to correct location
  - Cassette texture images are generated
  - Script files reference correct item/sound IDs
  - Lua music defs are written
```

### test_build_vinyl.py

```
Given: 3 minimal .ogg files, a cover image, and a valid BuildConfig with vinyl enabled
When: build_vinyl(config) is called
Then:
  - Output directory contains correct PZ mod structure
  - Vinyl record/album textures are generated
  - All songs mapped in GlobalMusic
  - Workshop images generated
```

### test_build_mixed.py

```
Given: 3 minimal .ogg files, a cover image, and a BuildConfig with both cassette+vinyl
When: build_mixed_from_config(config) is called
Then:
  - Both cassette and vinyl assets generated
  - Single mod structure (not duplicated)
  - All scripts reference correct item types
```

### test_cli.py

```
Given: A temp directory with sample audio and assets
When: CLI is invoked with --name, --mod-id, --audio-dir, --out-dir flags
Then:
  - Exit code 0
  - Output directory contains valid mod structure
```

## Smoke Tests

### test_import.py

```python
def test_all_public_imports():
    from simple_moozic_builder import (
        BuildConfig, AudioTrackEntry, BuildTrackEvent,
        safe_song_stem, app_root, bundled_resource_root,
        audio_cache_root, bootstrap_runtime_folders,
        ensure_audio_workspace, refresh_song_catalog,
        convert_single_audio_file, create_song_from_sources,
        locate_ffplay, build_mixed_from_config,
        render_workshop_square_image,
    )
```

## Coverage Targets

| Module | Target | Rationale |
|--------|--------|-----------|
| `core/` | >90% | Pure logic, easily testable |
| `audio/` | >75% | Some paths require ffmpeg/soundfile |
| `image/` | >80% | Real PIL operations, testable with small images |
| `pz/` | >90% | File generation, easily testable |
| `build/` | >70% | Integration-heavy, some paths require full asset set |
| `cli/` | >60% | Smoke tests + argument parsing |
| `ui/` | 0% | Manual testing only (for now) |

## Golden Output Strategy

Before refactoring begins:
1. Run the current code against a fixed set of inputs
2. Capture the full output directory tree (file names, sizes, text file contents)
3. Store as `tests/fixtures/golden/`
4. Post-refactor integration tests compare against golden output
5. Binary files (images, audio) are compared by size ± 5% (compression variance)
6. Text files (scripts, Lua, mod.info) are compared exactly
