"""Unit tests for simple_moozic_builder.audio.catalog."""

from __future__ import annotations

from pathlib import Path

import pytest

from simple_moozic_builder.audio.catalog import (
    refresh_song_catalog,
    collect_available_oggs,
)


class TestRefreshSongCatalog:
    def test_empty_dir_returns_empty_list(self, tmp_path: Path) -> None:
        result = refresh_song_catalog(tmp_path)
        assert result == []

    def test_ogg_in_source_root_is_ready(
        self, tmp_path: Path, sample_ogg: Path
    ) -> None:
        """An OGG already in the audio dir should appear as 'ready'."""
        import shutil

        # Use a separate subdirectory to avoid SameFileError
        audio_dir = tmp_path / "audio"
        audio_dir.mkdir()
        shutil.copy2(str(sample_ogg), str(audio_dir / sample_ogg.name))
        result = refresh_song_catalog(audio_dir)
        assert len(result) >= 1
        entry = result[0]
        assert entry.status == "ready"

    def test_returns_audio_track_entries(
        self, tmp_path: Path, sample_ogg: Path
    ) -> None:
        import shutil

        audio_dir = tmp_path / "audio"
        audio_dir.mkdir()
        shutil.copy2(str(sample_ogg), str(audio_dir / sample_ogg.name))
        result = refresh_song_catalog(audio_dir)
        from simple_moozic_builder.core.constants import AudioTrackEntry

        for entry in result:
            assert isinstance(entry, AudioTrackEntry)

    def test_non_audio_file_ignored(self, tmp_path: Path) -> None:
        (tmp_path / "README.txt").write_text("not audio", encoding="utf-8")
        result = refresh_song_catalog(tmp_path)
        assert result == []


class TestCollectAvailableOggs:
    def test_empty_dir_returns_empty(self, tmp_path: Path) -> None:
        result = collect_available_oggs(tmp_path)
        assert result == []

    def test_ogg_in_cache_included(self, tmp_path: Path, sample_ogg: Path) -> None:
        import shutil
        from simple_moozic_builder.audio.workspace import ensure_audio_workspace

        _, cache_root = ensure_audio_workspace(tmp_path)
        shutil.copy2(str(sample_ogg), str(cache_root / sample_ogg.name))
        result = collect_available_oggs(tmp_path)
        assert len(result) == 1
        assert result[0].suffix.lower() == ".ogg"
