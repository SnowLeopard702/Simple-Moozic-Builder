"""CLI entry point — argument parsing and ``main()``.

This module provides:
- ``parse_args()`` — argparse-based CLI with an interactive fallback
- ``main()`` — bootstrap, build, and exit

Public API:
    parse_args() -> argparse.Namespace
    main() -> int
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..core.paths import (
    bootstrap_runtime_folders,
    default_assets_root,
    default_audio_root,
    default_output_root,
    default_cover_root,
    default_poster_root,
)
from ..audio.workspace import audio_cache_root
from ..audio.catalog import refresh_song_catalog
from ..audio.convert import convert_audio_library
from ..build.cassette import build_cassette
from ..build.vinyl import build_vinyl
from .interactive import (
    _parse_yes_no,
    _parse_vinyl_art_placement,
    _is_image_file,
    _resolve_cover_choice,
    _prompt_text,
)


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments or run the interactive setup wizard."""
    parser = argparse.ArgumentParser(description="Simple True Moozic child-mod builder")
    sub = parser.add_subparsers(dest="mode", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--mod-id", required=True, help="Generated mod id/folder name")
    common.add_argument("--name", help="Display name (default: mod id)")
    common.add_argument(
        "--author",
        default="local-builder",
        help="Author field for mod.info (comma-separated supported)",
    )
    common.add_argument(
        "--audio-dir",
        type=Path,
        default=default_audio_root(),
        help="Folder containing .ogg files",
    )
    common.add_argument(
        "--out-dir", type=Path, default=default_output_root(), help="Output folder"
    )
    common.add_argument(
        "--assets-root",
        type=Path,
        default=default_assets_root(),
        help="Path to builder assets folder",
    )
    common.add_argument(
        "--parent-mod-id",
        default="TrueMoozic",
        help="Optional required parent mod id; leave blank for standalone",
    )
    common.add_argument(
        "--convert-audio",
        action="store_true",
        help="Convert supported audio into Conversions cache before build",
    )
    common.add_argument(
        "--force-rebuild-ogg",
        action="store_true",
        help="Force rebuild all cached OGG files",
    )

    c = sub.add_parser("cassette", parents=[common], help="Build cassette pack")
    c.add_argument("--seed", type=int, help="Random seed for cassette texture picks")
    c.add_argument(
        "--cover", type=Path, help="Cover image (PNG/JPG) for custom cassette mode"
    )
    c.add_argument(
        "--custom-cassettes",
        choices=("y", "n", "yes", "no"),
        default="n",
        help="y=build custom per-song cassette textures, n=use random built-in cassette variants",
    )

    v = sub.add_parser("vinyl", parents=[common], help="Build vinyl pack")
    v.add_argument(
        "--cover", type=Path, help="Cover image (PNG/JPG) for custom vinyl mode"
    )
    v.add_argument(
        "--custom-vinyls",
        choices=("y", "n", "yes", "no"),
        default="y",
        help="y=build custom per-song vinyl textures, n=use random built-in vinyl variants",
    )
    v.add_argument(
        "--vinyl-art-placement",
        default="inside",
        help="Custom vinyl placement mode: inside or outside",
    )

    if len(sys.argv) > 1:
        ns = parser.parse_args()
        if getattr(ns, "mode", None) == "cassette":
            ns.custom_cassettes = _parse_yes_no(ns.custom_cassettes, default=False)
        if getattr(ns, "mode", None) == "vinyl":
            ns.custom_vinyls = _parse_yes_no(ns.custom_vinyls, default=True)
            ns.vinyl_art_placement = _parse_vinyl_art_placement(
                ns.vinyl_art_placement, default="inside"
            )
        return ns

    # --- Interactive wizard ---
    while True:
        print("Simple True Moozic Builder (interactive)")
        mode_raw = _prompt_text("Mode (cassette/vinyl)", required=False).lower()
        if not mode_raw:
            mode_raw = "cassette"
        mode = "vinyl" if mode_raw.startswith("v") else "cassette"

        mod_id = _prompt_text("Mod ID (folder/module id)")
        name = _prompt_text("Display name", mod_id, required=False) or mod_id

        audio_dir = default_audio_root()
        audio_dir.mkdir(parents=True, exist_ok=True)
        catalog = refresh_song_catalog(audio_dir)
        found_oggs = [e.ogg for e in catalog if e.ogg.exists()]
        print(f"Audio folder: {audio_dir}")
        print(f"Found {len(catalog)} source audio file(s)")
        print(
            f"Ready {len(found_oggs)} cached .ogg file(s) in {audio_cache_root(audio_dir)}"
        )

        convert_now = _parse_yes_no(
            input("Convert/refresh Conversions cache now? (y/n): ").strip().lower(),
            default=True,
        )
        if convert_now:
            force = _parse_yes_no(
                input("Rebuild all OGG files? (y/n): ").strip().lower(), default=False
            )
            summary = convert_audio_library(audio_dir=audio_dir, force=force)
            print(
                "Conversion summary: "
                f"total={summary['total']} converted={summary['converted']} copied={summary['copied']} "
                f"skipped={summary['skipped']} failed={summary['failed']}"
            )

        proceed = input("Proceed? (y/n): ").strip().lower()
        if proceed == "n":
            print("Restarting setup...")
            continue
        if proceed != "y":
            print("Please enter 'y' or 'n'. Restarting setup...")
            continue

        out_dir = default_output_root()
        out_dir.mkdir(parents=True, exist_ok=True)
        print(f"Output folder: {out_dir}")
        assets_root = default_assets_root()
        print(f"Assets root: {assets_root}")
        cover_root = default_cover_root()
        cover_root.mkdir(parents=True, exist_ok=True)
        cover_images = [p for p in cover_root.iterdir() if _is_image_file(p)]
        print(f"Cover folder: {cover_root}")
        print(f"Found {len(cover_images)} image file(s)")
        workshop_cover = None
        while True:
            cover_raw = input(
                "Do you have a workshop cover image in the folder? (Hit Enter for Default) : "
            ).strip()
            if not cover_raw:
                break
            workshop_cover = _resolve_cover_choice(cover_root, cover_raw)
            if workshop_cover is not None:
                print(f"Using workshop cover image: {workshop_cover.name}")
                break
            print(
                "No matching image found in cover folder. Please try again or press Enter for default."
            )

        ns = argparse.Namespace(
            mode=mode,
            mod_id=mod_id,
            name=name,
            author="local-builder",
            audio_dir=audio_dir,
            out_dir=out_dir,
            assets_root=assets_root,
            parent_mod_id="TrueMoozic",
            workshop_cover=workshop_cover,
            convert_audio=False,
            force_rebuild_ogg=False,
        )

        if mode == "vinyl":
            custom_raw = input("Custom Vinyls? (y/n): ").strip().lower()
            ns.custom_vinyls = _parse_yes_no(custom_raw, default=True)
            if ns.custom_vinyls:
                place_raw = (
                    input(
                        "Would you like the image on the inside or outside of the record? (inside/outside): "
                    )
                    .strip()
                    .lower()
                )
                ns.vinyl_art_placement = _parse_vinyl_art_placement(
                    place_raw, default="inside"
                )
                default_song_cover = default_poster_root() / "poster.png"
                song_covers: dict[str, Path] = {}
                for idx, ogg in enumerate(found_oggs, start=1):
                    while True:
                        cover_raw = input(f"Song {idx} cover image: ").strip()
                        if not cover_raw:
                            song_covers[ogg.name] = default_song_cover
                            break
                        resolved = _resolve_cover_choice(cover_root, cover_raw)
                        if resolved is not None:
                            song_covers[ogg.name] = resolved
                            break
                        print(
                            "No matching image found in cover folder. Please try again or press Enter for default."
                        )
                ns.song_covers = song_covers
                ns.cover = default_song_cover
            else:
                ns.vinyl_art_placement = "inside"
                ns.song_covers = {}
                ns.cover = None
        else:
            custom_raw = input("Custom Cassettes? (y/n): ").strip().lower()
            ns.custom_cassettes = _parse_yes_no(custom_raw, default=False)
            ns.seed = None
            if ns.custom_cassettes:
                default_song_cover = default_poster_root() / "poster.png"
                song_covers_c: dict[str, Path] = {}
                for idx, ogg in enumerate(found_oggs, start=1):
                    while True:
                        cover_raw = input(f"Song {idx} cover image: ").strip()
                        if not cover_raw:
                            song_covers_c[ogg.name] = default_song_cover
                            break
                        resolved = _resolve_cover_choice(cover_root, cover_raw)
                        if resolved is not None:
                            song_covers_c[ogg.name] = resolved
                            break
                        print(
                            "No matching image found in cover folder. Please try again or press Enter for default."
                        )
                ns.song_covers = song_covers_c
                ns.cover = default_song_cover
            else:
                ns.song_covers = {}
                ns.cover = None

        return ns


def main() -> int:
    """Bootstrap runtime folders, parse args, run build, return exit code."""
    bootstrap_runtime_folders()
    args = parse_args()
    args.name = args.name or args.mod_id
    args.audio_dir = args.audio_dir.resolve()
    args.out_dir = args.out_dir.resolve()
    args.assets_root = args.assets_root.resolve()
    args.workshop_cover = (
        args.workshop_cover.resolve() if getattr(args, "workshop_cover", None) else None
    )
    args.parent_mod_id = str(getattr(args, "parent_mod_id", "TrueMoozic") or "").strip()
    args.standalone_bundle = bool(
        getattr(args, "standalone_bundle", False) or not args.parent_mod_id
    )
    if getattr(args, "cover", None) is not None:
        args.cover = args.cover.resolve()
    if getattr(args, "song_covers", None):
        args.song_covers = {k: v.resolve() for k, v in args.song_covers.items()}

    if not args.assets_root.exists():
        raise SystemExit(f"Assets folder not found: {args.assets_root}")
    if not args.audio_dir.exists():
        raise SystemExit(f"Audio folder not found: {args.audio_dir}")

    if getattr(args, "convert_audio", False) or getattr(
        args, "force_rebuild_ogg", False
    ):
        summary = convert_audio_library(
            audio_dir=args.audio_dir,
            force=getattr(args, "force_rebuild_ogg", False),
        )
        print(
            "Conversion summary: "
            f"total={summary['total']} converted={summary['converted']} copied={summary['copied']} "
            f"skipped={summary['skipped']} failed={summary['failed']}"
        )

    if args.mode == "cassette":
        out = build_cassette(args)
    else:
        out = build_vinyl(args)

    print(f"Built mod at: {out}")
    return 0
