"""Unit tests for simple_moozic_builder.pz.mod_info."""

from __future__ import annotations

from pathlib import Path

import pytest

from simple_moozic_builder.pz.mod_info import (
    write_mod_info,
    standalone_core_defs_module_name,
    write_standalone_music_defs,
)
from simple_moozic_builder.pz.mod_layout import build_mod_layout


class TestWriteModInfo:
    def _make_layout(self, tmp_path: Path, mod_id: str = "TestMod") -> dict:
        return build_mod_layout(tmp_path, mod_id)

    def test_writes_mod_info_files(self, tmp_path: Path) -> None:
        layout = self._make_layout(tmp_path)
        write_mod_info(
            mod_base=layout["mod_base"],
            v42=layout["v42"],
            name="Test Pack",
            mod_id="TestMod",
        )
        assert (layout["mod_base"] / "mod.info").exists()
        assert (layout["v42"] / "mod.info").exists()

    def test_mod_info_contains_name(self, tmp_path: Path) -> None:
        layout = self._make_layout(tmp_path)
        write_mod_info(layout["mod_base"], layout["v42"], "My Cool Pack", "MyCoolPack")
        content = (layout["mod_base"] / "mod.info").read_text(encoding="utf-8")
        assert "My Cool Pack" in content

    def test_mod_info_contains_id(self, tmp_path: Path) -> None:
        layout = self._make_layout(tmp_path, "SpecificId")
        write_mod_info(layout["mod_base"], layout["v42"], "Pack", "SpecificId")
        content = (layout["mod_base"] / "mod.info").read_text(encoding="utf-8")
        assert "SpecificId" in content

    def test_mod_info_contains_require_when_parent_set(self, tmp_path: Path) -> None:
        layout = self._make_layout(tmp_path)
        write_mod_info(
            layout["mod_base"],
            layout["v42"],
            "Pack",
            "TestMod",
            parent_mod_id="TrueMoozic",
        )
        content = (layout["mod_base"] / "mod.info").read_text(encoding="utf-8")
        assert "require" in content.lower()
        assert "TrueMoozic" in content

    def test_mod_info_no_require_when_parent_empty(self, tmp_path: Path) -> None:
        layout = self._make_layout(tmp_path)
        write_mod_info(
            layout["mod_base"], layout["v42"], "Pack", "TestMod", parent_mod_id=""
        )
        content = (layout["mod_base"] / "mod.info").read_text(encoding="utf-8")
        assert "require" not in content.lower()

    def test_mod_info_contains_author(self, tmp_path: Path) -> None:
        layout = self._make_layout(tmp_path)
        write_mod_info(
            layout["mod_base"], layout["v42"], "Pack", "TestMod", author="test-author"
        )
        content = (layout["mod_base"] / "mod.info").read_text(encoding="utf-8")
        assert "test-author" in content

    def test_both_mod_info_files_identical(self, tmp_path: Path) -> None:
        layout = self._make_layout(tmp_path)
        write_mod_info(layout["mod_base"], layout["v42"], "Pack", "TestMod")
        c1 = (layout["mod_base"] / "mod.info").read_text(encoding="utf-8")
        c2 = (layout["v42"] / "mod.info").read_text(encoding="utf-8")
        assert c1 == c2


class TestStandaloneCoreDefs:
    def test_returns_string(self) -> None:
        result = standalone_core_defs_module_name("MyMod")
        assert isinstance(result, str)

    def test_contains_mod_id(self) -> None:
        result = standalone_core_defs_module_name("MyMod")
        assert "MyMod" in result

    def test_ends_with_music_core_defs(self) -> None:
        result = standalone_core_defs_module_name("MyMod")
        assert result.endswith("_MusicCoreDefs")

    def test_empty_mod_id_fallback(self) -> None:
        result = standalone_core_defs_module_name("")
        assert "MusicCoreDefs" in result


class TestWriteStandaloneMusicDefs:
    def test_writes_lua_file(self, tmp_path: Path) -> None:
        lua_dir = tmp_path / "lua_shared"
        lua_dir.mkdir()
        module_name = write_standalone_music_defs(lua_dir, "TestMod")
        assert (lua_dir / f"{module_name}.lua").exists()

    def test_returns_module_name(self, tmp_path: Path) -> None:
        lua_dir = tmp_path / "lua_shared"
        lua_dir.mkdir()
        result = write_standalone_music_defs(lua_dir, "TestMod")
        assert isinstance(result, str)
        assert result

    def test_lua_content_has_global_music(self, tmp_path: Path) -> None:
        lua_dir = tmp_path / "lua_shared"
        lua_dir.mkdir()
        module_name = write_standalone_music_defs(lua_dir, "TestMod")
        content = (lua_dir / f"{module_name}.lua").read_text(encoding="utf-8")
        assert "GlobalMusic" in content
