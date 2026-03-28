"""Unit tests for simple_moozic_builder.audio.workspace."""

from __future__ import annotations

from pathlib import Path

import pytest

from simple_moozic_builder.audio.workspace import (
    audio_source_root,
    audio_cache_root,
    ensure_audio_workspace,
)
from simple_moozic_builder.core.constants import (
    AUDIO_CACHE_FOLDER_NAME,
    LEGACY_AUDIO_CACHE_FOLDER_NAME,
)


class TestAudioCacheRoot:
    def test_regular_dir_returns_subfolder(self, tmp_path: Path) -> None:
        result = audio_cache_root(tmp_path)
        # Should be a subfolder, not the dir itself
        assert result != tmp_path

    def test_cache_dir_returns_self(self, tmp_path: Path) -> None:
        cache_dir = tmp_path / AUDIO_CACHE_FOLDER_NAME
        cache_dir.mkdir()
        result = audio_cache_root(cache_dir)
        assert result == cache_dir

    def test_legacy_cache_dir_returns_self(self, tmp_path: Path) -> None:
        if not LEGACY_AUDIO_CACHE_FOLDER_NAME:
            pytest.skip("No legacy cache folder name configured")
        legacy_dir = tmp_path / LEGACY_AUDIO_CACHE_FOLDER_NAME
        legacy_dir.mkdir()
        result = audio_cache_root(legacy_dir)
        assert result == legacy_dir

    def test_prefers_canonical_over_legacy(self, tmp_path: Path) -> None:
        if not LEGACY_AUDIO_CACHE_FOLDER_NAME or not AUDIO_CACHE_FOLDER_NAME:
            pytest.skip("Cache folder names not configured")
        # Neither exists yet — should return preferred (canonical)
        result = audio_cache_root(tmp_path)
        assert AUDIO_CACHE_FOLDER_NAME in str(result)


class TestEnsureAudioWorkspace:
    def test_creates_two_directories(self, tmp_path: Path) -> None:
        src_root, cache_root = ensure_audio_workspace(tmp_path)
        assert src_root.is_dir()
        assert cache_root.is_dir()

    def test_returns_paths(self, tmp_path: Path) -> None:
        src_root, cache_root = ensure_audio_workspace(tmp_path)
        assert isinstance(src_root, Path)
        assert isinstance(cache_root, Path)

    def test_idempotent(self, tmp_path: Path) -> None:
        ensure_audio_workspace(tmp_path)
        src_root, cache_root = ensure_audio_workspace(tmp_path)  # call again
        assert src_root.is_dir()
        assert cache_root.is_dir()
