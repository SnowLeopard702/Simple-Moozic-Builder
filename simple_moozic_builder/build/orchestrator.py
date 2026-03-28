"""Build orchestrator — config-driven entry points.

Provides the high-level ``build_mod_from_config`` and
``build_mixed_from_config`` functions that accept plain ``dict`` configs
(as persisted in JSON project files) and delegate to the appropriate
single-format builders.

Public API:
    build_mod_from_config(config, on_track) -> Path
    build_mixed_from_config(config, on_track) -> Path
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path
from typing import Callable, Optional

from ..core.constants import BuildTrackEvent
from ..core.paths import default_audio_root, default_poster_root
from ..audio.workspace import audio_cache_root
from ..audio.catalog import collect_available_oggs
from ..audio.convert import convert_single_audio_file
from ..audio.mix import _copy_ogg_with_mix_meta, _read_mix_metadata
from ..pz.workshop_txt import write_workshop, workshop_song_lines, _workshop_mode_label
from ..cli.interactive import _parse_vinyl_art_placement
from .cassette import build_cassette
from .vinyl import build_vinyl


def build_mod_from_config(
    config: dict, on_track: Optional[Callable[[BuildTrackEvent], None]] = None
) -> Path:
    """Build a single-format (cassette or vinyl) mod from a config dict."""
    mode = (config.get("mode") or "cassette").lower()
    args = argparse.Namespace(**config)
    args.name = getattr(args, "name", None) or args.mod_id
    args.author = str(
        getattr(args, "author", "local-builder") or "local-builder"
    ).strip()
    args.audio_dir = Path(args.audio_dir).resolve()
    args.out_dir = Path(args.out_dir).resolve()
    args.assets_root = Path(args.assets_root).resolve()
    args.workshop_cover = (
        Path(args.workshop_cover).resolve()
        if getattr(args, "workshop_cover", None)
        else None
    )
    args.add_name_to_poster = bool(getattr(args, "add_name_to_poster", True))
    if getattr(args, "cover", None):
        args.cover = Path(args.cover).resolve()
    if getattr(args, "song_covers", None):
        args.song_covers = {k: Path(v).resolve() for k, v in args.song_covers.items()}
    if getattr(args, "ordered_oggs", None):
        args.ordered_oggs = [Path(p).resolve() for p in args.ordered_oggs]
    args.parent_mod_id = str(getattr(args, "parent_mod_id", "TrueMoozic") or "").strip()
    args.standalone_bundle = bool(getattr(args, "standalone_bundle", False))

    args.audio_dir = audio_cache_root(args.audio_dir)
    if mode == "vinyl":
        args.custom_vinyls = bool(getattr(args, "custom_vinyls", True))
        args.vinyl_art_placement = _parse_vinyl_art_placement(
            getattr(args, "vinyl_art_placement", "inside"), default="inside"
        )
        return build_vinyl(args, on_track=on_track)

    args.custom_cassettes = bool(getattr(args, "custom_cassettes", False))
    args.seed = getattr(args, "seed", None)
    return build_cassette(args, on_track=on_track)


def build_mixed_from_config(
    config: dict, on_track: Optional[Callable[[BuildTrackEvent], None]] = None
) -> Path:
    """Build a mixed (cassette + vinyl) mod from a config dict."""
    base_audio_dir = Path(config.get("audio_dir", default_audio_root())).resolve()
    workshop_cover_raw = config.get("workshop_cover")
    fallback_cover = (
        Path(workshop_cover_raw).resolve()
        if workshop_cover_raw
        else (default_poster_root() / "poster.png").resolve()
    )
    if not fallback_cover.exists():
        raise SystemExit(f"Fallback cover not found: {fallback_cover}")

    all_oggs = collect_available_oggs(base_audio_dir)
    ogg_by_name = {p.name: p for p in all_oggs}

    track_modes = config.get("track_modes") or {}
    cassette_oggs: list[Path] = []
    vinyl_oggs: list[Path] = []
    workshop_oggs: list[Path] = []
    workshop_seen: set[str] = set()
    cassette_covers: dict[str, Path] = {}
    vinyl_covers: dict[str, Path] = {}
    cassette_b_sides: dict[str, Path] = {}
    cassette_display_names: dict[str, str] = {}
    cassette_use_random: set[str] = set()
    vinyl_b_sides: dict[str, Path] = {}
    vinyl_display_names: dict[str, str] = {}
    vinyl_use_random: set[str] = set()
    vinyl_placements: dict[str, str] = {}
    workshop_b_sides: dict[str, Path] = {}
    workshop_display_names: dict[str, str] = {}
    workshop_mode_labels: dict[str, str] = {}

    for ogg_name, mode_cfg in track_modes.items():
        ogg_path = ogg_by_name.get(ogg_name)
        if ogg_path is None:
            source_override = mode_cfg.get("source_path")
            if source_override:
                src = Path(source_override)
                if src.exists() and src.is_file():
                    if src.suffix.lower() == ".ogg":
                        ogg_path = src
                    else:
                        try:
                            converted = convert_single_audio_file(
                                src, base_audio_dir, force=False
                            )
                            if converted.ogg.exists():
                                ogg_path = converted.ogg
                        except Exception:
                            ogg_path = None
        if ogg_path is None:
            cache_override = mode_cfg.get("cached_ogg_path")
            if cache_override:
                cached = Path(cache_override)
                if (
                    cached.exists()
                    and cached.is_file()
                    and cached.suffix.lower() == ".ogg"
                ):
                    ogg_path = cached
        if ogg_path is None:
            continue

        include_cassette = bool(mode_cfg.get("cassette", False))
        include_vinyl = bool(mode_cfg.get("vinyl", False))
        cover = mode_cfg.get("cover")
        b_side = mode_cfg.get("b_side")
        display_name = str(mode_cfg.get("display_name") or "").strip()
        placement = _parse_vinyl_art_placement(
            mode_cfg.get("vinyl_art_placement", "inside"), default="inside"
        )

        if include_cassette:
            cassette_oggs.append(ogg_path)
            if cover:
                cassette_covers[ogg_name] = Path(cover)
            else:
                cassette_use_random.add(ogg_name)
            if b_side:
                cassette_b_sides[ogg_name] = Path(b_side)
            if display_name:
                cassette_display_names[ogg_name] = display_name
        if include_vinyl:
            vinyl_oggs.append(ogg_path)
            if cover:
                vinyl_covers[ogg_name] = Path(cover)
            else:
                vinyl_use_random.add(ogg_name)
            if b_side:
                vinyl_b_sides[ogg_name] = Path(b_side)
            if display_name:
                vinyl_display_names[ogg_name] = display_name
            vinyl_placements[ogg_name] = placement
        if include_cassette or include_vinyl:
            if ogg_name not in workshop_seen:
                workshop_seen.add(ogg_name)
                workshop_oggs.append(ogg_path)
            workshop_mode_labels[ogg_name] = _workshop_mode_label(
                include_cassette, include_vinyl, bool(_read_mix_metadata(ogg_path))
            )
            if b_side:
                workshop_b_sides[ogg_name] = Path(b_side)
            if display_name:
                workshop_display_names[ogg_name] = display_name

    if not cassette_oggs and not vinyl_oggs:
        raise SystemExit("No songs selected for cassette or vinyl build.")

    total_tracks = len(cassette_oggs) + len(vinyl_oggs)
    emitted = 0

    def make_wrapped_cb(offset: int, mode_label: str):
        def _wrapped(event: BuildTrackEvent):
            if not on_track:
                return
            on_track(
                BuildTrackEvent(
                    index=offset + event.index,
                    total=total_tracks,
                    title=f"[{mode_label}] {event.title}",
                    thumbnail=event.thumbnail,
                )
            )

        return _wrapped

    output_path: Path | None = None
    with tempfile.TemporaryDirectory(prefix="smb_mixed_") as tmp_root:
        tmp_root_path = Path(tmp_root)

        if cassette_oggs:
            cassette_cache = tmp_root_path / "cassette" / "_ogg"
            cassette_cache.mkdir(parents=True, exist_ok=True)
            for p in cassette_oggs:
                _copy_ogg_with_mix_meta(p, cassette_cache / p.name)

            cassette_cfg = dict(config)
            cassette_cfg.update(
                {
                    "mode": "cassette",
                    "audio_dir": cassette_cache,
                    "cover": fallback_cover,
                    "song_covers": cassette_covers,
                    "song_b_sides": cassette_b_sides,
                    "song_display_names": cassette_display_names,
                    "song_use_random_cassette": sorted(cassette_use_random),
                    "custom_cassettes": bool(cassette_covers),
                    "ordered_oggs": cassette_oggs,
                }
            )
            output_path = build_mod_from_config(
                cassette_cfg, on_track=make_wrapped_cb(emitted, "cassette")
            )
            emitted += len(cassette_oggs)

        if vinyl_oggs:
            vinyl_cache = tmp_root_path / "vinyl" / "_ogg"
            vinyl_cache.mkdir(parents=True, exist_ok=True)
            for p in vinyl_oggs:
                _copy_ogg_with_mix_meta(p, vinyl_cache / p.name)

            vinyl_cfg = dict(config)
            vinyl_cfg.update(
                {
                    "mode": "vinyl",
                    "audio_dir": vinyl_cache,
                    "cover": fallback_cover,
                    "song_covers": vinyl_covers,
                    "song_b_sides": vinyl_b_sides,
                    "song_display_names": vinyl_display_names,
                    "song_use_random_vinyl": sorted(vinyl_use_random),
                    "song_vinyl_art_placement": vinyl_placements,
                    "custom_vinyls": bool(vinyl_covers),
                    "ordered_oggs": vinyl_oggs,
                }
            )
            output_path = build_mod_from_config(
                vinyl_cfg, on_track=make_wrapped_cb(emitted, "vinyl")
            )

    if output_path is None:
        raise SystemExit("Build failed to produce output path.")
    # Mixed builds can run cassette and vinyl passes separately, each writing workshop.txt.
    # Rewrite once with the combined selected song list so cassette-only or vinyl-only rows
    # are not lost to the final pass overwrite.
    write_workshop(
        output_path,
        str(config.get("name") or config.get("mod_id") or "Simple Moozic Builder Pack"),
        workshop_song_lines(
            workshop_oggs,
            workshop_b_sides,
            workshop_display_names,
            workshop_mode_labels,
        ),
    )
    return output_path
