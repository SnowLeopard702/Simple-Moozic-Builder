"""Smoke test — verify all public package imports resolve."""

from __future__ import annotations


def test_all_public_imports() -> None:
    from simple_moozic_builder import (
        BuildConfig,
        AudioTrackEntry,
        BuildTrackEvent,
        safe_song_stem,
        app_root,
        bundled_resource_root,
        audio_cache_root,
        bootstrap_runtime_folders,
        ensure_audio_workspace,
        refresh_song_catalog,
        convert_single_audio_file,
        create_song_from_sources,
        locate_ffplay,
        build_mixed_from_config,
        render_workshop_square_image,
        default_assets_root,
        default_audio_root,
        default_cover_root,
        default_output_root,
    )

    # Quick sanity — all are not None
    assert BuildConfig is not None
    assert AudioTrackEntry is not None
    assert BuildTrackEvent is not None
    assert callable(safe_song_stem)
    assert callable(app_root)


def test_subpackage_imports() -> None:
    from simple_moozic_builder.core import BuildConfig, AudioTrackEntry, BuildTrackEvent
    from simple_moozic_builder.core.sanitize import safe_song_stem, sanitize_id
    from simple_moozic_builder.core.paths import ensure, bootstrap_runtime_folders
    from simple_moozic_builder.audio import (
        refresh_song_catalog,
        convert_single_audio_file,
    )
    from simple_moozic_builder.image import render_workshop_square_image
    from simple_moozic_builder.pz import build_mod_layout, write_mod_info
    from simple_moozic_builder.build import build_mixed_from_config

    # parse_args and main are intentionally not re-exported from cli.__init__
    # to avoid circular imports — import directly from cli.main
    from simple_moozic_builder.cli.main import parse_args, main

    assert callable(parse_args)
    assert callable(main)
