"""Unit tests for simple_moozic_builder.pz.workshop_txt."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from simple_moozic_builder.pz.workshop_txt import (
    write_workshop,
    _workshop_mode_label,
    _workshop_mix_table_lines,
    workshop_song_lines,
)


class TestWorkshopModeLabel:
    def test_cassette_only(self) -> None:
        result = _workshop_mode_label(
            include_cassette=True, include_vinyl=False, is_mixtape=False
        )
        assert "Cassette" in result
        assert "Vinyl" not in result

    def test_vinyl_only(self) -> None:
        result = _workshop_mode_label(
            include_cassette=False, include_vinyl=True, is_mixtape=False
        )
        assert "Vinyl" in result
        assert "Cassette" not in result

    def test_both_cassette_and_vinyl(self) -> None:
        result = _workshop_mode_label(
            include_cassette=True, include_vinyl=True, is_mixtape=False
        )
        assert "Cassette" in result
        assert "Vinyl" in result

    def test_neither_returns_empty(self) -> None:
        result = _workshop_mode_label(
            include_cassette=False, include_vinyl=False, is_mixtape=False
        )
        assert result == ""

    def test_mixtape_prefix(self) -> None:
        result = _workshop_mode_label(
            include_cassette=True, include_vinyl=False, is_mixtape=True
        )
        assert "Mixtape" in result

    def test_wrapped_in_italic_tags(self) -> None:
        result = _workshop_mode_label(
            include_cassette=True, include_vinyl=False, is_mixtape=False
        )
        assert result.startswith("[i]")
        assert result.endswith("[/i]")


class TestWorkshopMixTableLines:
    def test_returns_list(self) -> None:
        result = _workshop_mix_table_lines(["Track A", "Track B"])
        assert isinstance(result, list)

    def test_contains_tracks(self) -> None:
        result = _workshop_mix_table_lines(["Track A", "Track B"])
        combined = "\n".join(result)
        assert "Track A" in combined
        assert "Track B" in combined

    def test_starts_with_table_tag(self) -> None:
        result = _workshop_mix_table_lines(["X"])
        assert result[0] == "[table]"

    def test_ends_with_table_close(self) -> None:
        result = _workshop_mix_table_lines(["X"])
        assert result[-1] == "[/table]"

    def test_empty_tracks(self) -> None:
        result = _workshop_mix_table_lines([])
        assert "[table]" in result[0]
        assert "[/table]" in result[-1]


class TestWriteWorkshop:
    def test_writes_workshop_txt(self, tmp_path: Path) -> None:
        write_workshop(tmp_path, "My Pack")
        assert (tmp_path / "workshop.txt").exists()

    def test_contains_title(self, tmp_path: Path) -> None:
        write_workshop(tmp_path, "Awesome Pack")
        content = (tmp_path / "workshop.txt").read_text(encoding="utf-8")
        assert "Awesome Pack" in content

    def test_contains_version(self, tmp_path: Path) -> None:
        write_workshop(tmp_path, "Pack")
        content = (tmp_path / "workshop.txt").read_text(encoding="utf-8")
        assert "version=1" in content

    def test_contains_songs(self, tmp_path: Path) -> None:
        write_workshop(tmp_path, "Pack", songs=["Song A", "Song B"])
        content = (tmp_path / "workshop.txt").read_text(encoding="utf-8")
        assert "Song A" in content
        assert "Song B" in content

    def test_no_songs_no_song_list_header(self, tmp_path: Path) -> None:
        write_workshop(tmp_path, "Pack", songs=[])
        content = (tmp_path / "workshop.txt").read_text(encoding="utf-8")
        assert "Song List" not in content

    def test_contains_tags(self, tmp_path: Path) -> None:
        write_workshop(tmp_path, "Pack")
        content = (tmp_path / "workshop.txt").read_text(encoding="utf-8")
        assert "tags=" in content


class TestWorkshopSongLines:
    def _make_ogg(self, tmp_path: Path, name: str) -> Path:
        p = tmp_path / name
        p.touch()
        return p

    def test_returns_list(self, tmp_path: Path) -> None:
        ogg = self._make_ogg(tmp_path, "my_song.ogg")
        # Patch _read_mix_metadata to return empty (no mixtape)
        with patch(
            "simple_moozic_builder.pz.workshop_txt._read_mix_metadata", return_value=[]
        ):
            result = workshop_song_lines([ogg])
        assert isinstance(result, list)
        assert len(result) >= 1

    def test_song_name_in_output(self, tmp_path: Path) -> None:
        ogg = self._make_ogg(tmp_path, "my_song.ogg")
        with patch(
            "simple_moozic_builder.pz.workshop_txt._read_mix_metadata", return_value=[]
        ):
            result = workshop_song_lines([ogg])
        combined = "\n".join(result)
        assert "my song" in combined.lower() or "my_song" in combined.lower()

    def test_display_name_override(self, tmp_path: Path) -> None:
        ogg = self._make_ogg(tmp_path, "track01.ogg")
        with patch(
            "simple_moozic_builder.pz.workshop_txt._read_mix_metadata", return_value=[]
        ):
            result = workshop_song_lines(
                [ogg], song_display_names={"track01.ogg": "Custom Name"}
            )
        combined = "\n".join(result)
        assert "Custom Name" in combined

    def test_empty_ogg_list(self, tmp_path: Path) -> None:
        result = workshop_song_lines([])
        assert result == []
