"""Core constants, data types, and utilities.

Public re-exports from this subpackage:
    BuildConfig, AudioTrackEntry, BuildTrackEvent
    safe_song_stem, sanitize_id, unique_sanitize_id, display_name_from_file
    app_root, bundled_resource_root, ensure, write, copy_file_if_exists
    prune_empty_dirs, bootstrap_runtime_folders
    default_assets_root, default_audio_root, default_output_root
    default_cover_root, default_poster_root
    All AUDIO_*/CASSETTE_*/VINYL_* constants
"""

from .constants import (
    CASSETTE_TILE,
    VINYL_TILE,
    CASSETTE_VARIANT_MIN,
    CASSETTE_VARIANT_MAX,
    VINYL_RECORD_VARIANT_MIN,
    VINYL_RECORD_VARIANT_MAX,
    VINYL_ALBUM_VARIANT_MIN,
    VINYL_ALBUM_VARIANT_MAX,
    AUDIO_FOLDER_NAME,
    AUDIO_CACHE_FOLDER_NAME,
    LEGACY_AUDIO_FOLDER_NAME,
    LEGACY_AUDIO_CACHE_FOLDER_NAME,
    AUDIO_SOURCE_EXTENSIONS,
    MIX_META_SUFFIX,
    AudioTrackEntry,
    BuildTrackEvent,
)
from .config import BuildConfig
from .paths import (
    app_root,
    bundled_resource_root,
    ensure,
    write,
    _safe_console_print,
    copy_file_if_exists,
    prune_empty_dirs,
    bootstrap_runtime_folders,
    default_assets_root,
    default_audio_root,
    default_output_root,
    default_cover_root,
    default_poster_root,
)
from .sanitize import (
    safe_song_stem,
    sanitize_id,
    unique_sanitize_id,
    display_name_from_file,
    _pz_safe_display_text,
    _safe_audio_output_name,
)

__all__ = [
    "CASSETTE_TILE",
    "VINYL_TILE",
    "CASSETTE_VARIANT_MIN",
    "CASSETTE_VARIANT_MAX",
    "VINYL_RECORD_VARIANT_MIN",
    "VINYL_RECORD_VARIANT_MAX",
    "VINYL_ALBUM_VARIANT_MIN",
    "VINYL_ALBUM_VARIANT_MAX",
    "AUDIO_FOLDER_NAME",
    "AUDIO_CACHE_FOLDER_NAME",
    "LEGACY_AUDIO_FOLDER_NAME",
    "LEGACY_AUDIO_CACHE_FOLDER_NAME",
    "AUDIO_SOURCE_EXTENSIONS",
    "MIX_META_SUFFIX",
    "AudioTrackEntry",
    "BuildTrackEvent",
    "BuildConfig",
    "app_root",
    "bundled_resource_root",
    "ensure",
    "write",
    "_safe_console_print",
    "copy_file_if_exists",
    "prune_empty_dirs",
    "bootstrap_runtime_folders",
    "default_assets_root",
    "default_audio_root",
    "default_output_root",
    "default_cover_root",
    "default_poster_root",
    "safe_song_stem",
    "sanitize_id",
    "unique_sanitize_id",
    "display_name_from_file",
    "_pz_safe_display_text",
    "_safe_audio_output_name",
]
