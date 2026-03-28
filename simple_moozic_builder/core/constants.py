"""Module-level constants for Simple Moozic Builder.

Defines all shared constant values and core data types used throughout
the package.

Public API:
    CASSETTE_TILE, VINYL_TILE — PZ tile names
    CASSETTE_VARIANT_MIN/MAX, VINYL_*_VARIANT_MIN/MAX — variant ranges
    AUDIO_FOLDER_NAME, AUDIO_CACHE_FOLDER_NAME — folder conventions
    AUDIO_SOURCE_EXTENSIONS — accepted input audio extensions
    MIX_META_SUFFIX — suffix for mix metadata sidecar files
    AudioTrackEntry — dataclass for a song in the catalog
    BuildTrackEvent — dataclass for build progress callbacks
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

CASSETTE_TILE = "tsarcraft_music_01_62"
VINYL_TILE = "tsarcraft_music_01_63"
CASSETTE_VARIANT_MIN = 1
CASSETTE_VARIANT_MAX = 19
VINYL_RECORD_VARIANT_MIN = 1
VINYL_RECORD_VARIANT_MAX = 5
VINYL_ALBUM_VARIANT_MIN = 1
VINYL_ALBUM_VARIANT_MAX = 12
AUDIO_FOLDER_NAME = "_ogg"
AUDIO_CACHE_FOLDER_NAME = "_ogg"
LEGACY_AUDIO_FOLDER_NAME = "Put your audio here"
LEGACY_AUDIO_CACHE_FOLDER_NAME = "Conversions"
AUDIO_SOURCE_EXTENSIONS = {
    ".ogg",
    ".mp3",
    ".wav",
    ".flac",
    ".m4a",
    ".aac",
    ".wma",
}
MIX_META_SUFFIX = ".smbmixmeta.json"


@dataclass
class AudioTrackEntry:
    """A song entry in the audio workspace catalog.

    Attributes:
        source: Path to the original source file.
        ogg: Path to the converted/cached OGG file.
        status: One of "ready", "needs_convert", "missing", etc.
        detail: Optional human-readable status detail.
    """

    source: Path
    ogg: Path
    status: str
    detail: str = ""


@dataclass
class BuildTrackEvent:
    """Progress event emitted during a build run.

    Attributes:
        index: 1-based index of the current track.
        total: Total number of tracks in the build.
        title: Display name of the current track.
        thumbnail: Optional path to a preview image for the track.
    """

    index: int
    total: int
    title: str
    thumbnail: Optional[Path] = None
