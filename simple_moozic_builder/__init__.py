"""Simple Moozic Builder — music pack builder for Project Zomboid.

Top-level public API re-exports the most commonly consumed symbols so that
callers can do::

    from simple_moozic_builder import build_mod_from_config, build_mixed_from_config
    from simple_moozic_builder import AudioTrackEntry, BuildTrackEvent, BuildConfig
"""

from .core.constants import AudioTrackEntry, BuildTrackEvent
from .core.config import BuildConfig
from .build.orchestrator import build_mod_from_config, build_mixed_from_config

__all__ = [
    "AudioTrackEntry",
    "BuildTrackEvent",
    "BuildConfig",
    "build_mod_from_config",
    "build_mixed_from_config",
]
