"""Simple Moozic Builder — music pack builder for Project Zomboid.

Top-level public API re-exports the most commonly consumed symbols so that
callers can do::

    from simple_moozic_builder import build_mod_from_config, build_mixed_from_config
    from simple_moozic_builder import AudioTrackEntry, BuildTrackEvent, BuildConfig
"""

from .core.constants import AudioTrackEntry, BuildTrackEvent
from .core.config import BuildConfig
from .core.sanitize import safe_song_stem
from .core.paths import (
    app_root,
    bundled_resource_root,
    bootstrap_runtime_folders,
    default_assets_root,
    default_audio_root,
    default_cover_root,
    default_output_root,
)
from .audio.workspace import audio_cache_root, ensure_audio_workspace
from .audio.catalog import refresh_song_catalog
from .audio.convert import convert_single_audio_file, create_song_from_sources
from .audio.ffmpeg import locate_ffplay
from .image.workshop import render_workshop_square_image
from .build.orchestrator import build_mod_from_config, build_mixed_from_config

__all__ = [
    # Data types
    "AudioTrackEntry",
    "BuildTrackEvent",
    "BuildConfig",
    # Sanitize
    "safe_song_stem",
    # Paths
    "app_root",
    "bundled_resource_root",
    "bootstrap_runtime_folders",
    "default_assets_root",
    "default_audio_root",
    "default_cover_root",
    "default_output_root",
    # Audio
    "audio_cache_root",
    "ensure_audio_workspace",
    "refresh_song_catalog",
    "convert_single_audio_file",
    "create_song_from_sources",
    "locate_ffplay",
    # Image
    "render_workshop_square_image",
    # Build
    "build_mod_from_config",
    "build_mixed_from_config",
]
