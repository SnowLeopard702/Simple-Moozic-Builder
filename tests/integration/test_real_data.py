"""Real-data integration tests: FLAC→OGG conversion and full mod-build pipeline.

These tests use the actual input assets in tests/input_file_test/ and the
real assets/ directory at the repository root.  They are skipped automatically
when either resource is absent so the suite stays green in CI environments that
lack the large binary test fixtures.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

# ---------------------------------------------------------------------------
# Paths to real test assets (relative to repo root)
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ASSETS_ROOT = REPO_ROOT / "assets"
INPUT_DIR = REPO_ROOT / "tests" / "input_file_test"
FLAC_FILE = INPUT_DIR / "Life Is Strange OST - FLAC" / "Blackwell Academy.flac"
COVER_JPEG = INPUT_DIR / "cover_art.jpeg"

# ---------------------------------------------------------------------------
# pytest markers / skip conditions
# ---------------------------------------------------------------------------
needs_assets = pytest.mark.skipif(
    not ASSETS_ROOT.exists(),
    reason="Real assets/ directory not present — skipping real-data tests",
)
needs_flac = pytest.mark.skipif(
    not FLAC_FILE.exists(),
    reason="Real FLAC fixture not present — skipping FLAC conversion test",
)
needs_cover = pytest.mark.skipif(
    not COVER_JPEG.exists(),
    reason="Real cover JPEG not present — skipping cover-dependent tests",
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _make_cassette_args(
    audio_dir: Path,
    out_dir: Path,
    cover: Path | None = None,
    *,
    mod_id: str = "TestCassetteRealData",
    name: str = "Real Data Test Pack",
    custom_cassettes: bool = False,
    ordered_oggs: list[Path] | None = None,
    seed: int = 42,
) -> SimpleNamespace:
    """Build a SimpleNamespace that satisfies build_cassette(args)."""
    return SimpleNamespace(
        mod_id=mod_id,
        name=name,
        author="test-runner",
        audio_dir=audio_dir,
        out_dir=out_dir,
        assets_root=ASSETS_ROOT,
        parent_mod_id="TrueMoozic",
        standalone_bundle=False,
        custom_cassettes=custom_cassettes,
        seed=seed,
        cover=cover,
        song_covers={},
        workshop_cover=None,
        add_name_to_poster=True,
        ordered_oggs=ordered_oggs or [],
        song_display_names={},
        song_b_sides={},
        song_use_random_cassette=[],
    )


def _make_vinyl_args(
    audio_dir: Path,
    out_dir: Path,
    cover: Path | None = None,
    *,
    mod_id: str = "TestVinylRealData",
    name: str = "Real Data Vinyl Pack",
    custom_vinyls: bool = False,
    ordered_oggs: list[Path] | None = None,
    seed: int = 42,
) -> SimpleNamespace:
    """Build a SimpleNamespace that satisfies build_vinyl(args)."""
    return SimpleNamespace(
        mod_id=mod_id,
        name=name,
        author="test-runner",
        audio_dir=audio_dir,
        out_dir=out_dir,
        assets_root=ASSETS_ROOT,
        parent_mod_id="TrueMoozic",
        standalone_bundle=False,
        custom_vinyls=custom_vinyls,
        seed=seed,
        cover=cover,
        song_covers={},
        workshop_cover=None,
        add_name_to_poster=True,
        ordered_oggs=ordered_oggs or [],
        song_display_names={},
        song_b_sides={},
        song_use_random_vinyl=[],
        vinyl_art_placement="inside",
        song_vinyl_art_placement={},
    )


# ===========================================================================
# Test 1: FLAC → OGG conversion
# ===========================================================================


@needs_flac
def test_convert_flac_to_ogg(tmp_path: Path) -> None:
    """convert_single_audio_file converts the real FLAC to a valid OGG."""
    from simple_moozic_builder.audio.convert import convert_single_audio_file

    audio_dir = tmp_path / "audio"
    audio_dir.mkdir()

    entry = convert_single_audio_file(FLAC_FILE, audio_dir, force=True)

    assert entry.status == "ready", (
        f"Unexpected status: {entry.status!r} — {entry.detail}"
    )
    assert entry.ogg.exists(), f"OGG not created at: {entry.ogg}"
    assert entry.ogg.suffix.lower() == ".ogg"
    assert entry.ogg.stat().st_size > 0, "OGG file is empty"

    # Stem should match the FLAC stem (sanitised to filename-safe)
    assert entry.ogg.stem == FLAC_FILE.stem, (
        f"OGG stem {entry.ogg.stem!r} != FLAC stem {FLAC_FILE.stem!r}"
    )


# ===========================================================================
# Test 2: convert_audio_library picks up the FLAC from a source folder
# ===========================================================================


@needs_flac
def test_convert_audio_library_with_real_flac(tmp_path: Path) -> None:
    """convert_audio_library processes the real FLAC and reports 1 converted."""
    from simple_moozic_builder.audio.convert import convert_audio_library

    audio_dir = tmp_path / "audio"
    audio_dir.mkdir()
    # Place a copy of the FLAC in the audio workspace root
    shutil.copy2(FLAC_FILE, audio_dir / FLAC_FILE.name)

    events: list = []
    summary = convert_audio_library(audio_dir, force=True, progress_cb=events.append)

    assert summary["total"] >= 1
    assert summary["failed"] == 0
    assert summary["converted"] >= 1 or summary["copied"] >= 1

    ready = [e for e in events if e.status == "ready"]
    assert ready, "No ready entries from convert_audio_library"
    ogg_paths = [e.ogg for e in ready]
    for ogg in ogg_paths:
        assert ogg.exists(), f"OGG missing: {ogg}"
        assert ogg.stat().st_size > 0


# ===========================================================================
# Test 3: build_cassette with random variants (no custom cover required)
# ===========================================================================


@needs_flac
@needs_assets
def test_build_cassette_random_variants(tmp_path: Path) -> None:
    """build_cassette produces a valid mod directory using random cassette variants."""
    from simple_moozic_builder.audio.convert import convert_single_audio_file
    from simple_moozic_builder.build.cassette import build_cassette

    audio_dir = tmp_path / "audio"
    audio_dir.mkdir()
    entry = convert_single_audio_file(FLAC_FILE, audio_dir, force=True)
    assert entry.status == "ready"

    out_dir = tmp_path / "out"
    args = _make_cassette_args(
        audio_dir=entry.ogg.parent,
        out_dir=out_dir,
        cover=None,
        custom_cassettes=False,
        ordered_oggs=[entry.ogg],
        seed=0,
    )

    events: list = []
    mod_root = build_cassette(args, on_track=events.append)

    # --- structural assertions ---
    assert mod_root.exists(), f"Mod root not created: {mod_root}"
    mod_infos = list(mod_root.rglob("mod.info"))
    assert mod_infos, "mod.info missing from mod tree"

    # At least one .txt script file should exist
    scripts = list(mod_root.rglob("*.txt"))
    assert any("Sounds" in s.name for s in scripts), "No *_Sounds.txt found"
    assert any("Items" in s.name for s in scripts), "No *_Items.txt found"
    assert any("Models" in s.name for s in scripts), "No *_Models.txt found"

    # The OGG should be copied into media/sound/
    ogg_copies = list(mod_root.rglob("*.ogg"))
    assert ogg_copies, "No .ogg files copied into the mod"

    # on_track callback should have been called once (one track)
    assert len(events) == 1
    assert events[0].index == 1
    assert events[0].total == 1


# ===========================================================================
# Test 4: build_cassette with custom cassette cover (needs JPEG)
# ===========================================================================


@needs_flac
@needs_cover
@needs_assets
def test_build_cassette_custom_cover(tmp_path: Path) -> None:
    """build_cassette with custom_cassettes=True and a real JPEG cover image."""
    from simple_moozic_builder.audio.convert import convert_single_audio_file
    from simple_moozic_builder.build.cassette import build_cassette

    audio_dir = tmp_path / "audio"
    audio_dir.mkdir()
    entry = convert_single_audio_file(FLAC_FILE, audio_dir, force=True)
    assert entry.status == "ready"

    out_dir = tmp_path / "out"
    args = _make_cassette_args(
        audio_dir=entry.ogg.parent,
        out_dir=out_dir,
        cover=COVER_JPEG,
        custom_cassettes=True,
        ordered_oggs=[entry.ogg],
        seed=0,
    )

    events: list = []
    mod_root = build_cassette(args, on_track=events.append)

    assert mod_root.exists()
    # Cassette textures should exist when custom_cassettes=True
    textures = list(mod_root.rglob("*.png"))
    assert textures, "No .png textures generated for custom cassette"

    # HR cover should exist
    hr_pngs = list(mod_root.rglob("Cassette_*.png"))
    assert hr_pngs, "No HR Cassette_*.png cover image found"


# ===========================================================================
# Test 5: build_vinyl with random variants (no custom cover required)
# ===========================================================================


@needs_flac
@needs_assets
def test_build_vinyl_random_variants(tmp_path: Path) -> None:
    """build_vinyl produces a valid mod directory using random vinyl variants."""
    from simple_moozic_builder.audio.convert import convert_single_audio_file
    from simple_moozic_builder.build.vinyl import build_vinyl

    audio_dir = tmp_path / "audio"
    audio_dir.mkdir()
    entry = convert_single_audio_file(FLAC_FILE, audio_dir, force=True)
    assert entry.status == "ready"

    out_dir = tmp_path / "out"
    args = _make_vinyl_args(
        audio_dir=entry.ogg.parent,
        out_dir=out_dir,
        cover=None,
        custom_vinyls=False,
        ordered_oggs=[entry.ogg],
        seed=0,
    )

    events: list = []
    mod_root = build_vinyl(args, on_track=events.append)

    assert mod_root.exists(), f"Mod root not created: {mod_root}"
    mod_infos = list(mod_root.rglob("mod.info"))
    assert mod_infos, "mod.info missing from vinyl mod tree"

    scripts = list(mod_root.rglob("*.txt"))
    assert any("Vinyl_Sounds" in s.name for s in scripts), "No *_Vinyl_Sounds.txt found"
    assert any("Vinyl_Items" in s.name for s in scripts), "No *_Vinyl_Items.txt found"

    ogg_copies = list(mod_root.rglob("*.ogg"))
    assert ogg_copies, "No .ogg files copied into the vinyl mod"

    assert len(events) == 1


# ===========================================================================
# Test 6: build_vinyl with custom vinyl cover (needs JPEG)
# ===========================================================================


@needs_flac
@needs_cover
@needs_assets
def test_build_vinyl_custom_cover(tmp_path: Path) -> None:
    """build_vinyl with custom_vinyls=True and a real JPEG cover image."""
    from simple_moozic_builder.audio.convert import convert_single_audio_file
    from simple_moozic_builder.build.vinyl import build_vinyl

    audio_dir = tmp_path / "audio"
    audio_dir.mkdir()
    entry = convert_single_audio_file(FLAC_FILE, audio_dir, force=True)
    assert entry.status == "ready"

    out_dir = tmp_path / "out"
    args = _make_vinyl_args(
        audio_dir=entry.ogg.parent,
        out_dir=out_dir,
        cover=COVER_JPEG,
        custom_vinyls=True,
        ordered_oggs=[entry.ogg],
        seed=0,
    )

    events: list = []
    mod_root = build_vinyl(args, on_track=events.append)

    assert mod_root.exists()
    textures = list(mod_root.rglob("*.png"))
    assert textures, "No .png textures generated for custom vinyl"

    hr_pngs = list(mod_root.rglob("VinylAlbum_*.png"))
    assert hr_pngs, "No HR VinylAlbum_*.png cover image found"
