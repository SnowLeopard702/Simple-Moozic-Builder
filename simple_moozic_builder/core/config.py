"""BuildConfig dataclass — typed replacement for argparse.Namespace config bags.

All build pipeline functions accept a BuildConfig instance instead of the
legacy argparse.Namespace approach, providing full type safety and IDE support.

Public API:
    BuildConfig — dataclass with all build parameters
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class BuildConfig:
    """Typed, validated configuration for a music pack build run.

    Replaces the legacy argparse.Namespace config bag pattern.

    Attributes:
        name: Pack display name shown in PZ and on workshop.
        mod_id: PZ mod identifier (alphanumeric, max 48 chars).
        audio_dir: Path to the audio workspace (cache root containing .ogg files).
        out_dir: Output directory for the generated mod.
        assets_root: Path to the bundled assets directory.

        include_cassette: Whether to build cassette assets.
        include_vinyl: Whether to build vinyl assets.
        custom_cassettes: Use a custom cover image for cassettes (vs random variant).
        custom_vinyls: Use a custom cover image for vinyl records.

        ordered_oggs: Explicit ordered list of OGG paths to include.
        song_display_names: Maps ogg filename -> display name override.
        song_b_sides: Maps ogg filename -> b-side OGG path.
        song_covers: Maps ogg filename -> per-song cover image path.

        cover: Path to the default cover image (cassette/vinyl art).
        workshop_cover: Path to the workshop poster image.
        vinyl_art_placement: "inside" or "outside" for vinyl label placement.
        add_name_to_poster: Whether to overlay the mod name on the workshop poster.

        author: Author name for mod.info.
        parent_mod_id: Parent mod ID (default "TrueMoozic").
        seed: Random seed for reproducible variant selection.
        standalone_bundle: Whether to bundle standalone core defs.
    """

    name: str
    mod_id: str
    audio_dir: Path
    out_dir: Path
    assets_root: Path

    # Media type flags
    include_cassette: bool = True
    include_vinyl: bool = False
    custom_cassettes: bool = False
    custom_vinyls: bool = False

    # Audio track configuration
    ordered_oggs: list[Path] = field(default_factory=list)
    song_display_names: dict[str, str] = field(default_factory=dict)
    song_b_sides: dict[str, Path] = field(default_factory=dict)
    song_covers: dict[str, Path] = field(default_factory=dict)

    # Image configuration
    cover: Optional[Path] = None
    workshop_cover: Optional[Path] = None
    vinyl_art_placement: str = "inside"
    add_name_to_poster: bool = True

    # Identity
    author: str = "local-builder"
    parent_mod_id: str = "TrueMoozic"
    seed: Optional[int] = None
    standalone_bundle: bool = False
