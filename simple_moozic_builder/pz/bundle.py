"""Project Zomboid mod asset bundling — standalone texture/model redundancy copy.

Public API:
    bundle_standalone_redundancy(paths, assets_root) -> None
"""

from __future__ import annotations

from pathlib import Path

from ..core.constants import (
    CASSETTE_VARIANT_MIN,
    CASSETTE_VARIANT_MAX,
    VINYL_RECORD_VARIANT_MIN,
    VINYL_RECORD_VARIANT_MAX,
    VINYL_ALBUM_VARIANT_MIN,
    VINYL_ALBUM_VARIANT_MAX,
)
from ..core.paths import copy_file_if_exists


def bundle_standalone_redundancy(paths: dict[str, Path], assets_root: Path) -> None:
    """Copy all standalone-mode texture and model assets into the mod output paths.

    Copies cassette and vinyl variant pools plus required 3-D model files.
    Missing source files are silently skipped (copy_file_if_exists returns False).
    """
    textures_root = assets_root / "textures"
    models_root = assets_root / "models_X" / "WorldItems"
    out_textures = paths["textures"]
    out_models = paths["models"]

    model_names = [
        "TCTape.fbx",
        "TMVinylrecord.fbx",
        "TMVinylalbum.fbx",
        "TMVinylbooklet.fbx",
    ]
    for model_name in model_names:
        copy_file_if_exists(models_root / model_name, out_models / model_name)

    # Cassette random pools.
    for i in range(CASSETTE_VARIANT_MIN, CASSETTE_VARIANT_MAX + 1):
        copy_file_if_exists(
            textures_root / "Icons" / "Cassette" / f"Item_TCTape{i}.png",
            out_textures / "Icons" / "Cassette" / f"Item_TCTape{i}.png",
        )
        copy_file_if_exists(
            textures_root / "WorldItems" / "Cassette" / f"TCTape{i}.png",
            out_textures / "WorldItems" / "Cassette" / f"TCTape{i}.png",
        )
    copy_file_if_exists(
        textures_root / "WorldItems" / "Cassette" / "TCTape_UV.png",
        out_textures / "WorldItems" / "Cassette" / "TCTape_UV.png",
    )

    # Vinyl random pools.
    for i in range(VINYL_RECORD_VARIANT_MIN, VINYL_RECORD_VARIANT_MAX + 1):
        copy_file_if_exists(
            textures_root / "Icons" / "Vinyl" / f"Item_TCVinylrecord{i}.png",
            out_textures / "Icons" / "Vinyl" / f"Item_TCVinylrecord{i}.png",
        )
    for i in range(VINYL_RECORD_VARIANT_MIN, VINYL_RECORD_VARIANT_MAX + 1):
        copy_file_if_exists(
            textures_root / "WorldItems" / "Vinyl" / f"TMVinylrecord{i}.png",
            out_textures / "WorldItems" / "Vinyl" / f"TMVinylrecord{i}.png",
        )
    for i in range(VINYL_RECORD_VARIANT_MIN, VINYL_ALBUM_VARIANT_MAX + 1):
        copy_file_if_exists(
            textures_root / "WorldItems" / "Vinyl" / f"TCVinylrecord{i}.png",
            out_textures / "WorldItems" / "Vinyl" / f"TCVinylrecord{i}.png",
        )
        copy_file_if_exists(
            textures_root / "Icons" / "Vinyl" / "Album" / f"Item_TCVinylrecord{i}.png",
            out_textures / "Icons" / "Vinyl" / "Album" / f"Item_TCVinylrecord{i}.png",
        )
        copy_file_if_exists(
            textures_root
            / "WorldItems"
            / "Vinyl"
            / "Album"
            / f"Item_TCVinylrecord{i}.png",
            out_textures
            / "WorldItems"
            / "Vinyl"
            / "Album"
            / f"Item_TCVinylrecord{i}.png",
        )
        # Album inventory icon alias used by builder output.
        if not copy_file_if_exists(
            textures_root / f"Item_TCAlbum{i}.png",
            out_textures / f"Item_TCAlbum{i}.png",
        ):
            copy_file_if_exists(
                textures_root
                / "Icons"
                / "Vinyl"
                / "Album"
                / f"Item_TCVinylrecord{i}.png",
                out_textures / f"Item_TCAlbum{i}.png",
            )
