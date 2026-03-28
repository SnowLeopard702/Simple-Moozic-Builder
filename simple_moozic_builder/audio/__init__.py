"""Audio subpackage — conversion, catalog, and workspace management.

Public re-exports from this subpackage:
    audio_source_root, audio_cache_root, ensure_audio_workspace
    _collect_audio_sources
    _locate_ffmpeg, locate_ffplay, _candidate_binary_paths
    _audio_backend_mode, _soundfile_backend_ready
    _audio_trace_enabled, _audio_trace
    _resample_pcm16, _decode_to_pcm16
    _mix_meta_path, _write_mix_metadata, _read_mix_metadata
    _copy_ogg_with_mix_meta, _create_mix_with_soundfile
    _convert_with_soundfile
    convert_audio_library, convert_single_audio_file
    create_song_from_sources, rename_song_asset
    refresh_song_catalog, collect_available_oggs, find_oggs
"""

from .workspace import (
    audio_source_root,
    audio_cache_root,
    ensure_audio_workspace,
    _collect_audio_sources,
)
from .ffmpeg import (
    _candidate_binary_paths,
    _locate_ffmpeg,
    locate_ffplay,
)
from .decode import (
    _audio_backend_mode,
    _soundfile_backend_ready,
    _audio_trace_enabled,
    _audio_trace,
    _resample_pcm16,
    _decode_to_pcm16,
)
from .mix import (
    _mix_meta_path,
    _write_mix_metadata,
    _read_mix_metadata,
    _copy_ogg_with_mix_meta,
    _create_mix_with_soundfile,
)
from .convert import (
    _convert_with_soundfile,
    convert_audio_library,
    convert_single_audio_file,
    create_song_from_sources,
    rename_song_asset,
)
from .catalog import (
    refresh_song_catalog,
    collect_available_oggs,
    find_oggs,
)

__all__ = [
    "audio_source_root",
    "audio_cache_root",
    "ensure_audio_workspace",
    "_collect_audio_sources",
    "_candidate_binary_paths",
    "_locate_ffmpeg",
    "locate_ffplay",
    "_audio_backend_mode",
    "_soundfile_backend_ready",
    "_audio_trace_enabled",
    "_audio_trace",
    "_resample_pcm16",
    "_decode_to_pcm16",
    "_mix_meta_path",
    "_write_mix_metadata",
    "_read_mix_metadata",
    "_copy_ogg_with_mix_meta",
    "_create_mix_with_soundfile",
    "_convert_with_soundfile",
    "convert_audio_library",
    "convert_single_audio_file",
    "create_song_from_sources",
    "rename_song_asset",
    "refresh_song_catalog",
    "collect_available_oggs",
    "find_oggs",
]
