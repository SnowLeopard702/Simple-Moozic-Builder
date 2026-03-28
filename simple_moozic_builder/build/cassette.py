"""Cassette mod builder.

Assembles a True Moozic cassette child-mod from a collection of .ogg audio
files, optional cover art, and project metadata.

Public API:
    build_cassette(args, on_track) -> Path
"""

from __future__ import annotations

import random
import shutil
from pathlib import Path
from typing import Callable, Optional

from PIL import Image

from ..core.constants import (
    CASSETTE_TILE,
    CASSETTE_VARIANT_MIN,
    CASSETTE_VARIANT_MAX,
    BuildTrackEvent,
)
from ..core.paths import write, prune_empty_dirs, _safe_console_print
from ..core.sanitize import (
    unique_sanitize_id,
    display_name_from_file,
    _pz_safe_display_text,
    _safe_audio_output_name,
)
from ..audio.catalog import find_oggs
from ..image.compositing import compose_with_template, compose_record_with_mask_overlay
from ..image.cover import _save_hr_cover
from ..pz.mod_layout import build_mod_layout
from ..pz.mod_info import write_mod_info, write_standalone_music_defs
from ..pz.workshop_txt import write_workshop, workshop_song_lines, _workshop_mode_label
from ..pz.bundle import bundle_standalone_redundancy
from ..image.workshop import write_workshop_images
from ..audio.mix import _read_mix_metadata


def build_cassette(
    args, on_track: Optional[Callable[[BuildTrackEvent], None]] = None
) -> Path:
    """Build a cassette child-mod from *args* and return the mod root path."""
    ordered_oggs = [Path(p) for p in (getattr(args, "ordered_oggs", None) or [])]
    oggs = [
        p
        for p in ordered_oggs
        if p.exists() and p.is_file() and p.suffix.lower() == ".ogg"
    ] or find_oggs(args.audio_dir)
    if not oggs:
        raise SystemExit(f"No .ogg files found in: {args.audio_dir}")
    if (
        args.custom_cassettes
        and (not getattr(args, "cover", None) or not args.cover.is_file())
        and not getattr(args, "song_covers", None)
    ):
        raise SystemExit(f"Cover not found: {args.cover}")

    if args.seed is not None:
        random.seed(args.seed)

    paths = build_mod_layout(args.out_dir, args.mod_id)
    write_mod_info(
        paths["mod_base"],
        paths["v42"],
        args.name,
        args.mod_id,
        getattr(args, "parent_mod_id", "TrueMoozic"),
        getattr(args, "author", "local-builder"),
    )
    write_workshop(
        paths["root"],
        args.name,
        workshop_song_lines(
            oggs,
            getattr(args, "song_b_sides", {}) or {},
            getattr(args, "song_display_names", {}) or {},
            {
                ogg.name: _workshop_mode_label(
                    True, False, bool(_read_mix_metadata(ogg))
                )
                for ogg in oggs
            },
        ),
    )
    write_workshop_images(
        paths,
        args.workshop_cover,
        args.name,
        add_name_overlay=bool(getattr(args, "add_name_to_poster", True)),
    )
    standalone_defs_module = "TCMusicDefenitions"
    if bool(getattr(args, "standalone_bundle", False)):
        bundle_standalone_redundancy(paths, args.assets_root)
        standalone_defs_module = write_standalone_music_defs(
            paths["lua_shared"], args.mod_id
        )

    sounds = [f"module {args.mod_id}", "{"]  # script sounds
    items = [f"module {args.mod_id}", "{", "\timports", "\t{", "\t\tBase", "\t}", ""]
    models = [f"module {args.mod_id}", "{", "\timports", "\t{", "\t\tBase", "\t}", ""]
    musicdefs = [f'require "{standalone_defs_module}"', ""]
    cassette_assignments: list[tuple[str, int]] = []
    cover_cache: dict[Path, Image.Image] = {}

    t_item_uv = None
    t_item_mask = None
    t_item_overlay = None
    t_world_uv = None
    t_world_mask = None
    t_world_overlay = None

    if args.custom_cassettes:
        tpl_base = args.assets_root / "template"
        if not tpl_base.exists():
            tpl_base = args.assets_root / "templatte"
        tpl_dir = (
            tpl_base / "cassette" if (tpl_base / "cassette").exists() else tpl_base
        )
        t_item_uv = Image.open(tpl_dir / "item_TMCassette_uv.png")
        t_world_uv = Image.open(tpl_dir / "TMCassette_uv.png")
        t_item_mask = (
            Image.open(tpl_dir / "item_TMCassette_Mask.png")
            if (tpl_dir / "item_TMCassette_Mask.png").exists()
            else None
        )
        t_item_overlay = (
            Image.open(tpl_dir / "item_TMCassette_Overlay.png")
            if (tpl_dir / "item_TMCassette_Overlay.png").exists()
            else None
        )
        t_world_mask = (
            Image.open(tpl_dir / "TMCassette_Mask.png")
            if (tpl_dir / "TMCassette_Mask.png").exists()
            else None
        )
        t_world_overlay = (
            Image.open(tpl_dir / "TMCassette_Overlay.png")
            if (tpl_dir / "TMCassette_Overlay.png").exists()
            else None
        )

    song_b_sides = getattr(args, "song_b_sides", {}) or {}
    song_display_names = getattr(args, "song_display_names", {}) or {}
    song_use_random_cassette = set(getattr(args, "song_use_random_cassette", []) or [])
    total_tracks = len(oggs)
    used_item_ids: set[str] = set()
    for idx, ogg in enumerate(oggs, start=1):
        iid = unique_sanitize_id(ogg.name, used_item_ids)
        disp = str(song_display_names.get(ogg.name) or display_name_from_file(ogg))
        disp_script = _pz_safe_display_text(disp)
        icon = ""
        model_name = ""
        thumb_path: Optional[Path] = None
        side_b_path = None
        side_b_out_name: str | None = None
        use_random_for_song = (not args.custom_cassettes) or (
            ogg.name in song_use_random_cassette
        )
        raw_b = song_b_sides.get(ogg.name)
        if raw_b:
            cand = Path(raw_b)
            if cand.exists() and cand.is_file():
                side_b_path = cand.resolve()
                side_b_out_name = _safe_audio_output_name(ogg.name, side_b=True)
                shutil.copy2(side_b_path, paths["sound"] / side_b_out_name)
        cassette_display_name = (
            f"Cassette {disp_script} (A-Side)"
            if side_b_path is not None
            else f"Cassette {disp_script}"
        )
        if not use_random_for_song:
            cover_path = args.cover
            if getattr(args, "song_covers", None):
                cover_path = args.song_covers.get(ogg.name, args.cover)
            thumb_path = cover_path
            if cover_path not in cover_cache:
                cover_cache[cover_path] = Image.open(cover_path).convert("RGBA")
            cover = cover_cache[cover_path]
            _save_hr_cover(cover_path, paths["hr"] / f"Cassette_{iid}.png")

            icon = f"TMCassette_{iid}"
            model_name = f"TMCassette_{iid}"
            cassette_assignments.append((disp, -1))

            item_png = f"item_TMCassette_{iid}.png"
            world_png = f"TMCassette_{iid}.png"

            if t_item_mask is not None and t_item_overlay is not None:
                compose_record_with_mask_overlay(
                    cover,
                    t_item_mask,
                    t_item_overlay,
                    trim_darken_factor=0.5,
                ).save(paths["textures"] / item_png)
            else:
                compose_with_template(cover, t_item_uv).save(
                    paths["textures"] / item_png
                )

            if t_world_mask is not None and t_world_overlay is not None:
                compose_record_with_mask_overlay(
                    cover,
                    t_world_mask,
                    t_world_overlay,
                    trim_darken_factor=0.5,
                ).save(paths["wtextures"] / world_png)
            else:
                compose_with_template(cover, t_world_uv).save(
                    paths["wtextures"] / world_png
                )

            generated_thumb = paths["wtextures"] / world_png
            if generated_thumb.exists():
                thumb_path = generated_thumb

            models.extend(
                [
                    f"\tmodel {model_name}",
                    "\t{",
                    "\t\tmesh = WorldItems/TCTape,",
                    f"\t\ttexture = WorldItems/TMCassette_{iid},",
                    "\t\tscale = 0.0005,",
                    "\t}",
                    "",
                ]
            )
        else:
            tape_n = random.randint(CASSETTE_VARIANT_MIN, CASSETTE_VARIANT_MAX)
            icon = f"TCTape{tape_n}"
            model_name = icon
            cassette_assignments.append((disp, tape_n))
            candidate_thumb = (
                args.assets_root
                / "textures"
                / "WorldItems"
                / "Cassette"
                / f"TCTape{tape_n}.png"
            )
            if candidate_thumb.exists():
                thumb_path = candidate_thumb

        ogg_out_name = _safe_audio_output_name(ogg.name)
        shutil.copy2(ogg, paths["sound"] / ogg_out_name)

        sounds.extend(
            [
                f"\tsound Cassette{iid}",
                "\t{",
                "\t\tcategory = True Music,",
                "\t\tmaster = Ambient,",
                "\t\tclip",
                "\t\t{",
                f"\t\t\tfile = media/sound/{args.mod_id}/{ogg_out_name},",
                "\t\t\tdistanceMax = 75,",
                "\t\t}",
                "\t}",
            ]
        )

        items.extend(
            [
                f"\titem Cassette{iid}",
                "\t{",
                "\t\tItemType\t\t=\tbase:normal,",
                "\t\tDisplayCategory = Entertainment,",
                "\t\tWeight\t\t\t=\t0.02,",
                f"\t\tIcon\t\t\t=\t{icon},",
                f"\t\tDisplayName\t\t=\t{cassette_display_name},",
                f"\t\tWorldStaticModel = {args.mod_id}.{model_name},",
                "\t\tCanSpawn\t\t=\ttrue,",
                "\t}",
                "",
            ]
        )

        musicdefs.append(f'GlobalMusic["Cassette{iid}"] = "{CASSETTE_TILE}"')
        if side_b_path is not None:
            sounds.extend(
                [
                    f"\tsound Cassette{iid}SideB",
                    "\t{",
                    "\t\tcategory = True Music,",
                    "\t\tmaster = Ambient,",
                    "\t\tclip",
                    "\t\t{",
                    f"\t\t\tfile = media/sound/{args.mod_id}/{side_b_out_name},",
                    "\t\t\tdistanceMax = 75,",
                    "\t\t}",
                    "\t}",
                ]
            )
            items.extend(
                [
                    f"\titem Cassette{iid}SideB",
                    "\t{",
                    "\t\tItemType\t\t=\tbase:normal,",
                    "\t\tDisplayCategory = Entertainment,",
                    "\t\tWeight\t\t\t=\t0.02,",
                    f"\t\tIcon\t\t\t=\t{icon},",
                    f"\t\tDisplayName\t\t=\tCassette {disp_script} (B-Side),",
                    f"\t\tWorldStaticModel = {args.mod_id}.{model_name},",
                    "\t\tCanSpawn\t\t=\ttrue,",
                    "\t}",
                    "",
                ]
            )
            musicdefs.append(f'GlobalMusic["Cassette{iid}SideB"] = "{CASSETTE_TILE}"')

        if on_track:
            on_track(
                BuildTrackEvent(
                    index=idx,
                    total=total_tracks,
                    title=disp_script,
                    thumbnail=thumb_path,
                )
            )

    sounds.append("}")
    items.append("}")
    if not args.custom_cassettes:
        for i in range(CASSETTE_VARIANT_MIN, CASSETTE_VARIANT_MAX + 1):
            models.extend(
                [
                    f"\tmodel TCTape{i}",
                    "\t{",
                    "\t\tmesh = WorldItems/TCTape,",
                    f"\t\ttexture = WorldItems/TCTape{i},",
                    "\t\tscale = 0.0005,",
                    "\t}",
                    "",
                ]
            )
    models.append("}")

    write(paths["scripts"] / f"{args.mod_id}_Sounds.txt", "\n".join(sounds))
    write(paths["scripts"] / f"{args.mod_id}_Items.txt", "\n".join(items))
    write(paths["scripts"] / f"{args.mod_id}_Models.txt", "\n".join(models))
    write(
        paths["lua_shared"] / f"{args.mod_id}_MusicDefs.lua",
        "\n".join(musicdefs) + "\n",
    )

    if cassette_assignments and not args.custom_cassettes:
        _safe_console_print("")
        _safe_console_print("Random Cassette Assignments")
        _safe_console_print("---------------------------")
        for idx, (name, tape_n) in enumerate(cassette_assignments, start=1):
            _safe_console_print(f"{idx:>2}. {name}: tape {tape_n}")
    if cassette_assignments and args.custom_cassettes:
        _safe_console_print("")
        _safe_console_print("Custom Cassette Covers")
        _safe_console_print("----------------------")
        for idx, (name, _) in enumerate(cassette_assignments, start=1):
            _safe_console_print(f"{idx:>2}. {name}: generated from selected cover")

    for im in cover_cache.values():
        try:
            im.close()
        except Exception:
            pass
    for im in (
        t_item_uv,
        t_item_mask,
        t_item_overlay,
        t_world_uv,
        t_world_mask,
        t_world_overlay,
    ):
        if im is None:
            continue
        try:
            im.close()
        except Exception:
            pass

    prune_empty_dirs(paths["media"])
    return paths["root"]
