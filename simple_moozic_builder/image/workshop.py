"""Workshop image bundle writer — icons, posters, previews, and HR cover.

Public API:
    write_workshop_images(paths, selected_cover, mod_name, add_name_overlay) -> None
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from ..core.paths import default_poster_root
from .cover import _save_hr_cover
from .overlay import render_workshop_square_image


def write_workshop_images(
    paths: dict[str, Path],
    selected_cover: Optional[Path],
    mod_name: str,
    add_name_overlay: bool = True,
) -> None:
    """Write all workshop image assets (icons, posters, previews, HR cover) into the mod output.

    Uses selected_cover for poster/preview when provided; falls back to bundled defaults.
    Raises SystemExit when any required default asset is missing.
    """
    poster_root = default_poster_root()
    default_icon = poster_root / "icon.png"
    default_poster = poster_root / "poster.png"
    default_preview = poster_root / "Preview.png"

    if not default_icon.exists():
        raise SystemExit(f"Missing default icon: {default_icon}")
    if not default_poster.exists():
        raise SystemExit(f"Missing default poster: {default_poster}")
    if not default_preview.exists():
        raise SystemExit(f"Missing default preview: {default_preview}")

    # Icon is always copied from the default bundled icon.
    for icon_target in (paths["mod_base"] / "icon.png", paths["v42"] / "icon.png"):
        shutil.copy2(default_icon, icon_target)

    # Poster/preview source:
    # - if the user selected a cover, use it for both
    # - otherwise use defaults from assets/poster
    poster_src = selected_cover if selected_cover is not None else default_poster
    preview_src = selected_cover if selected_cover is not None else default_preview

    poster_img = render_workshop_square_image(
        poster_src, 1024, mod_name, add_name_overlay=add_name_overlay
    )
    preview_img = render_workshop_square_image(
        preview_src, 256, mod_name, add_name_overlay=add_name_overlay
    )

    for poster_target in (
        paths["mod_base"] / "poster.png",
        paths["v42"] / "poster.png",
    ):
        poster_img.save(poster_target, format="PNG")

    # Write both name variants to match existing mixed usage in workshop folders.
    preview_img.save(paths["root"] / "Preview.png", format="PNG")
    preview_img.save(paths["root"] / "preview.png", format="PNG")
    _save_hr_cover(poster_src, paths["hr"] / "Poster.png")
