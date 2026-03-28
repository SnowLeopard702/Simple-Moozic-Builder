"""Project Zomboid mod directory layout creation.

Public API:
    build_mod_layout(out_dir, mod_id) -> dict[str, Path]
"""

from __future__ import annotations

from pathlib import Path

from ..core.paths import ensure


def build_mod_layout(out_dir: Path, mod_id: str) -> dict[str, Path]:
    """Create and return the standard PZ mod directory tree for mod_id inside out_dir.

    Returns a dict with keys:
        root, mod_base, common, v42, media,
        scripts, sound, models, textures, wtextures,
        lua_shared, lua_server_items, hr
    """
    root = out_dir / mod_id
    mod_base = root / "Contents" / "mods" / mod_id
    v42 = mod_base / "42"
    media = v42 / "media"
    common = mod_base / "common"

    paths = {
        "root": root,
        "mod_base": mod_base,
        "common": common,
        "v42": v42,
        "media": media,
        "scripts": ensure(media / "scripts"),
        "sound": ensure(common / "media" / "sound" / mod_id),
        "models": ensure(media / "models_X" / "WorldItems"),
        "textures": ensure(media / "textures"),
        "wtextures": ensure(media / "textures" / "WorldItems"),
        "lua_shared": ensure(media / "lua" / "shared"),
        "lua_server_items": ensure(media / "lua" / "server" / "Items"),
        "hr": ensure(media / "textures" / "HR"),
    }
    return paths
