"""Unit tests for simple_moozic_builder.core.config."""

from __future__ import annotations

from pathlib import Path
import pytest

from simple_moozic_builder.core.config import BuildConfig


class TestBuildConfigDefaults:
    def test_required_fields(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="Test Pack",
            mod_id="TestPack",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.name == "Test Pack"
        assert cfg.mod_id == "TestPack"

    def test_include_cassette_default_true(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.include_cassette is True

    def test_include_vinyl_default_false(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.include_vinyl is False

    def test_custom_cassettes_default_false(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.custom_cassettes is False

    def test_ordered_oggs_default_empty(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.ordered_oggs == []

    def test_song_display_names_default_empty(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.song_display_names == {}

    def test_author_default(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.author == "local-builder"

    def test_parent_mod_id_default(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.parent_mod_id == "TrueMoozic"

    def test_vinyl_art_placement_default(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.vinyl_art_placement == "inside"

    def test_cover_default_none(self, tmp_path: Path) -> None:
        cfg = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        assert cfg.cover is None

    def test_missing_required_fields_raises(self, tmp_path: Path) -> None:
        with pytest.raises(TypeError):
            BuildConfig()  # type: ignore[call-arg]

    def test_ordered_oggs_not_shared_between_instances(self, tmp_path: Path) -> None:
        """Mutable defaults must not be shared across instances."""
        cfg1 = BuildConfig(
            name="X",
            mod_id="X",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        cfg2 = BuildConfig(
            name="Y",
            mod_id="Y",
            audio_dir=tmp_path,
            out_dir=tmp_path,
            assets_root=tmp_path,
        )
        cfg1.ordered_oggs.append(tmp_path / "song.ogg")
        assert cfg2.ordered_oggs == []
