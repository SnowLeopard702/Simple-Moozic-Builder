"""Unit tests for simple_moozic_builder.core.paths."""

from __future__ import annotations

from pathlib import Path

import pytest

from simple_moozic_builder.core.paths import (
    app_root,
    ensure,
    write,
    copy_file_if_exists,
    prune_empty_dirs,
    bootstrap_runtime_folders,
)


def test_app_root_returns_path() -> None:
    root = app_root()
    assert isinstance(root, Path)
    assert root.exists()


def test_app_root_not_inside_package() -> None:
    """app_root() should point 3 levels above core/paths.py — to the repo root."""
    root = app_root()
    # The simple_moozic_builder package dir should be a child of app_root
    assert (root / "simple_moozic_builder").exists()


def test_ensure_creates_directory(tmp_path: Path) -> None:
    new_dir = tmp_path / "a" / "b" / "c"
    result = ensure(new_dir)
    assert new_dir.is_dir()
    assert result == new_dir


def test_ensure_existing_directory_is_no_op(tmp_path: Path) -> None:
    existing = tmp_path / "existing"
    existing.mkdir()
    result = ensure(existing)
    assert result == existing
    assert existing.is_dir()


def test_write_creates_file(tmp_path: Path) -> None:
    target = tmp_path / "sub" / "file.txt"
    write(target, "hello world")
    assert target.read_text(encoding="utf-8") == "hello world"


def test_write_overwrites_existing_file(tmp_path: Path) -> None:
    target = tmp_path / "file.txt"
    write(target, "first")
    write(target, "second")
    assert target.read_text(encoding="utf-8") == "second"


def test_copy_file_if_exists_copies_file(tmp_path: Path) -> None:
    src = tmp_path / "src.txt"
    src.write_text("content", encoding="utf-8")
    dst = tmp_path / "dst" / "dst.txt"
    result = copy_file_if_exists(src, dst)
    assert result is True
    assert dst.read_text(encoding="utf-8") == "content"


def test_copy_file_if_exists_missing_source(tmp_path: Path) -> None:
    src = tmp_path / "nonexistent.txt"
    dst = tmp_path / "dst.txt"
    result = copy_file_if_exists(src, dst)
    assert result is False
    assert not dst.exists()


def test_prune_empty_dirs_removes_empty(tmp_path: Path) -> None:
    empty = tmp_path / "a" / "b" / "c"
    empty.mkdir(parents=True)
    prune_empty_dirs(tmp_path)
    assert not (tmp_path / "a").exists()


def test_prune_empty_dirs_keeps_non_empty(tmp_path: Path) -> None:
    non_empty = tmp_path / "a" / "b"
    non_empty.mkdir(parents=True)
    (non_empty / "file.txt").write_text("data", encoding="utf-8")
    prune_empty_dirs(tmp_path)
    assert non_empty.exists()
    assert (non_empty / "file.txt").exists()


def test_prune_empty_dirs_noop_for_missing_root(tmp_path: Path) -> None:
    missing = tmp_path / "missing"
    prune_empty_dirs(missing)  # Should not raise


def test_bootstrap_runtime_folders_creates_dirs(tmp_path: Path) -> None:
    result = bootstrap_runtime_folders(tmp_path)
    assert "root" in result
    assert "audio" in result
    assert "audio_cache" in result
    assert "output" in result
    for key, path in result.items():
        assert path.exists(), f"Expected {key} dir to exist at {path}"


def test_bootstrap_runtime_folders_returns_paths(tmp_path: Path) -> None:
    result = bootstrap_runtime_folders(tmp_path)
    for v in result.values():
        assert isinstance(v, Path)
