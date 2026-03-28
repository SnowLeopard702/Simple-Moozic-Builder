"""Unit tests for simple_moozic_builder.pz.mod_layout."""

from __future__ import annotations

from pathlib import Path

import pytest

from simple_moozic_builder.pz.mod_layout import build_mod_layout


class TestBuildModLayout:
    def test_returns_dict(self, tmp_path: Path) -> None:
        result = build_mod_layout(tmp_path, "TestMod")
        assert isinstance(result, dict)

    def test_expected_keys_present(self, tmp_path: Path) -> None:
        result = build_mod_layout(tmp_path, "TestMod")
        expected_keys = {
            "root",
            "mod_base",
            "common",
            "v42",
            "media",
            "scripts",
            "sound",
            "models",
            "textures",
            "wtextures",
            "lua_shared",
            "lua_server_items",
            "hr",
        }
        assert expected_keys == set(result.keys())

    def test_all_paths_are_path_objects(self, tmp_path: Path) -> None:
        result = build_mod_layout(tmp_path, "TestMod")
        for key, val in result.items():
            assert isinstance(val, Path), f"{key} should be a Path"

    def test_directories_created(self, tmp_path: Path) -> None:
        result = build_mod_layout(tmp_path, "TestMod")
        # ensure() is called for leaf dirs; verify they exist
        for key in (
            "scripts",
            "sound",
            "models",
            "textures",
            "wtextures",
            "lua_shared",
            "lua_server_items",
            "hr",
        ):
            assert result[key].is_dir(), f"{key} should be a directory"

    def test_root_contains_mod_id(self, tmp_path: Path) -> None:
        result = build_mod_layout(tmp_path, "MyModId")
        assert "MyModId" in str(result["root"])

    def test_different_mod_ids_produce_different_roots(self, tmp_path: Path) -> None:
        r1 = build_mod_layout(tmp_path, "Mod1")
        r2 = build_mod_layout(tmp_path, "Mod2")
        assert r1["root"] != r2["root"]
