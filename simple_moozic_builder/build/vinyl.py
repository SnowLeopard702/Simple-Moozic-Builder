"""Vinyl mod builder.

Assembles a True Moozic vinyl child-mod from a collection of .ogg audio
files, cover art, and project metadata.

Public API:
    build_vinyl(args, on_track) -> Path
"""

from __future__ import annotations

import random
import shutil
from pathlib import Path
from typing import Callable, Optional

from PIL import Image

from ..core.constants import (
    VINYL_TILE,
    VINYL_RECORD_VARIANT_MIN,
    VINYL_RECORD_VARIANT_MAX,
    VINYL_ALBUM_VARIANT_MIN,
    VINYL_ALBUM_VARIANT_MAX,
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
from ..image.compositing import (
    compose_with_template,
    compose_record_with_mask_overlay,
    compose_item_album_with_skew,
)
from ..image.cover import (
    _save_hr_cover,
    _collect_numbered_variants,
    _validate_contiguous_variant_pool,
)
from ..pz.mod_layout import build_mod_layout
from ..pz.mod_info import write_mod_info, write_standalone_music_defs
from ..pz.workshop_txt import write_workshop, workshop_song_lines, _workshop_mode_label
from ..pz.bundle import bundle_standalone_redundancy
from ..image.workshop import write_workshop_images
from ..audio.mix import _read_mix_metadata
from ..cli.interactive import _parse_vinyl_art_placement


def build_vinyl(
    args, on_track: Optional[Callable[[BuildTrackEvent], None]] = None
) -> Path:
    """Build a vinyl child-mod from *args* and return the mod root path."""
    ordered_oggs = [Path(p) for p in (getattr(args, "ordered_oggs", None) or [])]
    oggs = [
        p
        for p in ordered_oggs
        if p.exists() and p.is_file() and p.suffix.lower() == ".ogg"
    ] or find_oggs(args.audio_dir)
    if not oggs:
        raise SystemExit(f"No .ogg files found in: {args.audio_dir}")
    if args.custom_vinyls and (
        not getattr(args, "cover", None) or not args.cover.is_file()
    ):
        raise SystemExit(f"Cover not found: {args.cover}")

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
                    False, True, bool(_read_mix_metadata(ogg))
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

    module_name = args.mod_id
    vinyl_art_placement = _parse_vinyl_art_placement(
        getattr(args, "vinyl_art_placement", "inside"), default="inside"
    )
    song_vinyl_art_placement = getattr(args, "song_vinyl_art_placement", {}) or {}
    song_use_random_vinyl = set(getattr(args, "song_use_random_vinyl", []) or [])
    cover_cache: dict[Path, Image.Image] = {}

    tpl_base = args.assets_root / "template"
    if not tpl_base.exists():
        tpl_base = args.assets_root / "templatte"
    tpl_dir = tpl_base / "vinyl" if (tpl_base / "vinyl").exists() else tpl_base

    t_item_album = None
    t_item_record = None
    t_item_record_inside_mask = None
    t_item_record_inside_overlay = None
    t_item_record_outside_mask = None
    t_item_record_outside_overlay = None
    t_album = None
    t_record = None
    t_record_inside_mask = None
    t_record_inside_overlay = None
    t_record_outside_mask = None
    t_record_outside_overlay = None
    t_item_record_outside_softlight = None
    t_record_outside_softlight = None

    needs_random_pool = (not args.custom_vinyls) or bool(song_use_random_vinyl)

    if args.custom_vinyls:
        item_album_new = tpl_dir / "item_TMVinylalbum_uv_new.png"
        t_item_album = Image.open(
            item_album_new
            if item_album_new.exists()
            else (tpl_dir / "item_TMVinylalbum_uv.png")
        )
        t_item_record = Image.open(tpl_dir / "item_TMVinylrecord_uv.png")
        t_album = Image.open(tpl_dir / "TMVinylalbum_uv.png")
        t_record = Image.open(tpl_dir / "TMVinylrecord_uv.png")
        t_item_record_inside_mask = (
            Image.open(tpl_dir / "item_TMVinylrecord_Mask.png")
            if (tpl_dir / "item_TMVinylrecord_Mask.png").exists()
            else None
        )
        t_item_record_inside_overlay = (
            Image.open(tpl_dir / "item_TMVinylrecord_Overlay.png")
            if (tpl_dir / "item_TMVinylrecord_Overlay.png").exists()
            else None
        )
        t_record_inside_mask = (
            Image.open(tpl_dir / "TMVinylrecord_Mask.png")
            if (tpl_dir / "TMVinylrecord_Mask.png").exists()
            else None
        )
        t_record_inside_overlay = (
            Image.open(tpl_dir / "TMVinylrecord_Overlay.png")
            if (tpl_dir / "TMVinylrecord_Overlay.png").exists()
            else None
        )

        world_outer_mask = tpl_dir / "TMVinylrecord_Outer_Mask.png"
        world_outer_overlay = tpl_dir / "TMVinylrecord_Outer_Overlay.png"
        world_outer_softlight = tpl_dir / "TMVinylrecord_Outer_SoftLight.png"
        if world_outer_mask.exists() and world_outer_overlay.exists():
            t_record_outside_mask = Image.open(world_outer_mask)
            t_record_outside_overlay = Image.open(world_outer_overlay)
            t_record_outside_softlight = (
                Image.open(world_outer_softlight)
                if world_outer_softlight.exists()
                else None
            )

        item_outer_mask = tpl_dir / "item_TMVinylrecord_Outer_Mask.png"
        item_outer_overlay = tpl_dir / "item_TMVinylrecord_Outer_Overlay.png"
        item_outer_softlight = tpl_dir / "item_TMVinylrecord_Outer_SoftLight.png"
        if item_outer_mask.exists() and item_outer_overlay.exists():
            t_item_record_outside_mask = Image.open(item_outer_mask)
            t_item_record_outside_overlay = Image.open(item_outer_overlay)
            t_item_record_outside_softlight = (
                Image.open(item_outer_softlight)
                if item_outer_softlight.exists()
                else t_record_outside_softlight
            )
    if needs_random_pool:
        assets_tex = args.assets_root / "textures"
        rec_icon = _collect_numbered_variants(
            assets_tex / "Icons" / "Vinyl", "Item_TCVinylrecord"
        )
        rec_world = _collect_numbered_variants(
            assets_tex / "WorldItems" / "Vinyl", "TMVinylrecord"
        )
        record_variants = sorted(set(rec_icon).intersection(rec_world))
        alb_icon = _collect_numbered_variants(
            assets_tex / "Icons" / "Vinyl" / "Album", "Item_TCVinylrecord"
        )
        alb_world = _collect_numbered_variants(
            assets_tex / "WorldItems" / "Vinyl" / "Album", "Item_TCVinylrecord"
        )
        album_variants = sorted(set(alb_icon).intersection(alb_world))
        if not record_variants:
            raise SystemExit(
                "No random vinyl-record variants found in assets/textures Icons+WorldItems Vinyl folders."
            )
        if not album_variants:
            raise SystemExit(
                "No random vinyl-album variants found in assets/textures Icons+WorldItems Vinyl/Album folders."
            )
        _validate_contiguous_variant_pool(
            "Random vinyl record variant pool",
            record_variants,
            VINYL_RECORD_VARIANT_MIN,
            VINYL_RECORD_VARIANT_MAX,
        )
        _validate_contiguous_variant_pool(
            "Random vinyl album variant pool",
            album_variants,
            VINYL_ALBUM_VARIANT_MIN,
            VINYL_ALBUM_VARIANT_MAX,
        )
        print(
            f"Random vinyl pool detected: records {VINYL_RECORD_VARIANT_MIN}..{VINYL_RECORD_VARIANT_MAX} "
            f"({len(record_variants)}), albums {VINYL_ALBUM_VARIANT_MIN}..{VINYL_ALBUM_VARIANT_MAX} "
            f"({len(album_variants)})"
        )

    sounds = [f"module {module_name}", "{", "\timports", "\t{", "\t\tBase", "\t}", ""]
    items = [f"module {module_name}", "{", "\timports", "\t{", "\t\tBase", "\t}", ""]
    models = [f"module {module_name}", "{", "\timports", "\t{", "\t\tBase", "\t}", ""]
    musicdefs = [f'require "{standalone_defs_module}"', ""]
    random_assignments: list[tuple[str, int, int]] = []

    song_b_sides = getattr(args, "song_b_sides", {}) or {}
    song_display_names = getattr(args, "song_display_names", {}) or {}
    total_tracks = len(oggs)
    used_item_ids: set[str] = set()
    for idx, ogg in enumerate(oggs, start=1):
        iid = unique_sanitize_id(ogg.name, used_item_ids)
        disp = str(song_display_names.get(ogg.name) or display_name_from_file(ogg))
        disp_script = _pz_safe_display_text(disp)
        thumb_path: Optional[Path] = None
        use_random_for_song = (not args.custom_vinyls) or (
            ogg.name in song_use_random_vinyl
        )
        side_b_path = None
        side_b_out_name: str | None = None
        raw_b = song_b_sides.get(ogg.name)
        if raw_b:
            cand = Path(raw_b)
            if cand.exists() and cand.is_file():
                side_b_path = cand.resolve()
                side_b_out_name = _safe_audio_output_name(ogg.name, side_b=True)
                shutil.copy2(side_b_path, paths["sound"] / side_b_out_name)

        if not use_random_for_song:
            cover_path = args.cover
            if getattr(args, "song_covers", None):
                cover_path = args.song_covers.get(ogg.name, args.cover)
            thumb_path = cover_path
            if cover_path not in cover_cache:
                cover_cache[cover_path] = Image.open(cover_path).convert("RGBA")
            cover = cover_cache[cover_path]
            _save_hr_cover(cover_path, paths["hr"] / f"VinylAlbum_{iid}.png")
        else:
            record_n = random.choice(record_variants)
            album_n = random.choice(album_variants)
            random_assignments.append((disp, record_n, album_n))
            # Builder visualization: prefer album-roll art for random vinyl rows
            # so preview tiles show the more distinct 1..12 covers.
            candidate_thumb = (
                args.assets_root
                / "textures"
                / "WorldItems"
                / "Vinyl"
                / f"TCVinylrecord{album_n}.png"
            )
            if not candidate_thumb.exists():
                candidate_thumb = (
                    args.assets_root
                    / "textures"
                    / "WorldItems"
                    / "Vinyl"
                    / f"TMVinylrecord{record_n}.png"
                )
            if candidate_thumb.exists():
                thumb_path = candidate_thumb

        ogg_out_name = _safe_audio_output_name(ogg.name)
        shutil.copy2(ogg, paths["sound"] / ogg_out_name)

        item_album_png = f"item_TMVinylalbum_{iid}.png"
        item_record_png = f"item_TMVinylrecord_{iid}.png"
        album_png = f"TMVinylalbum_{iid}.png"
        record_png = f"TMVinylrecord_{iid}.png"
        item_album_icon = f"TMVinylalbum_{iid}"
        item_record_icon = f"TMVinylrecord_{iid}"
        album_texture_id = f"WorldItems/{album_png[:-4]}"
        record_texture_id = f"WorldItems/{record_png[:-4]}"

        if not use_random_for_song:
            per_song_placement = _parse_vinyl_art_placement(
                song_vinyl_art_placement.get(ogg.name, vinyl_art_placement),
                default=vinyl_art_placement,
            )
            compose_item_album_with_skew(
                cover,
                t_item_album,
                target_w=23,
                target_h=32,
                bl_up_px=9,
                tr_down_px=9,
            ).save(paths["textures"] / item_album_png)
            item_mask = t_item_record_inside_mask
            item_overlay = t_item_record_inside_overlay
            world_mask = t_record_inside_mask
            world_overlay = t_record_inside_overlay
            item_softlight = None
            world_softlight = None

            if per_song_placement == "outside":
                if t_record_outside_mask is None or t_record_outside_overlay is None:
                    raise SystemExit(
                        "Outside vinyl placement selected, but required templates are missing: "
                        "TMVinylrecord_Outer_Mask.png and/or TMVinylrecord_Outer_Overlay.png"
                    )
                world_mask = t_record_outside_mask
                world_overlay = t_record_outside_overlay
                world_softlight = t_record_outside_softlight
                if (
                    t_item_record_outside_mask is not None
                    and t_item_record_outside_overlay is not None
                ):
                    item_mask = t_item_record_outside_mask
                    item_overlay = t_item_record_outside_overlay
                    item_softlight = t_item_record_outside_softlight
                else:
                    item_mask = world_mask
                    item_overlay = world_overlay
                    item_softlight = world_softlight

            if item_mask is not None and item_overlay is not None:
                compose_record_with_mask_overlay(
                    cover,
                    item_mask,
                    item_overlay,
                    pixelate_to=6,
                    softlight_img=item_softlight,
                ).resize((32, 32), Image.LANCZOS).save(
                    paths["textures"] / item_record_png
                )
            else:
                compose_with_template(cover, t_item_record).resize(
                    (32, 32), Image.LANCZOS
                ).save(paths["textures"] / item_record_png)
            compose_with_template(cover, t_album).resize(
                (150, 150), Image.LANCZOS
            ).save(paths["wtextures"] / album_png)
            if world_mask is not None and world_overlay is not None:
                compose_record_with_mask_overlay(
                    cover,
                    world_mask,
                    world_overlay,
                    softlight_img=world_softlight,
                ).resize((150, 150), Image.LANCZOS).save(
                    paths["wtextures"] / record_png
                )
            else:
                compose_with_template(cover, t_record).resize(
                    (150, 150), Image.LANCZOS
                ).save(paths["wtextures"] / record_png)

            generated_thumb = paths["wtextures"] / record_png
            if generated_thumb.exists():
                thumb_path = generated_thumb
        else:
            item_album_icon = f"TCAlbum{album_n}"
            item_record_icon = f"TCVinylrecord{record_n}"
            album_texture_id = f"WorldItems/Vinyl/TCVinylrecord{album_n}"
            record_texture_id = f"WorldItems/Vinyl/TMVinylrecord{record_n}"

        models.extend(
            [
                f"\tmodel TMVinylrecord_{iid}",
                "\t{",
                "\t\tmesh = WorldItems/TMVinylrecord,",
                f"\t\ttexture = {record_texture_id},",
                "\t\tscale = 0.12,",
                "\t}",
                "",
                f"\tmodel TMVinylalbum_{iid}",
                "\t{",
                "\t\tmesh = WorldItems/TMVinylalbum,",
                f"\t\ttexture = {album_texture_id},",
                "\t\tscale = 0.12,",
                "\t}",
                "",
            ]
        )

        items.extend(
            [
                f"\titem VinylAlbum{iid}",
                "\t{",
                "\t\tItemType\t\t=\tbase:normal,",
                "\t\tDisplayCategory = Entertainment,",
                "\t\tWeight\t\t\t=\t0.05,",
                f"\t\tIcon\t\t\t=\t{item_album_icon},",
                f"\t\tDisplayName\t\t=\tVinyl Album {disp_script},",
                f"\t\tWorldStaticModel = {module_name}.TMVinylalbum_{iid},",
                "\t\tCanSpawn\t\t=\ttrue,",
                "\t}",
                "",
                f"\titem Vinyl{iid}",
                "\t{",
                "\t\tItemType\t\t=\tbase:normal,",
                "\t\tDisplayCategory = Entertainment,",
                "\t\tWeight\t\t\t=\t0.02,",
                f"\t\tIcon\t\t\t=\t{item_record_icon},",
                f"\t\tDisplayName\t\t=\tVinyl {disp_script} (A-Side),",
                f"\t\tWorldStaticModel = {module_name}.TMVinylrecord_{iid},",
                "\t\tCanSpawn\t\t=\ttrue,",
                "\t}",
                "",
            ]
        )

        sounds.extend(
            [
                f"\tsound Vinyl{iid}",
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

        musicdefs.append(f'GlobalMusic["Vinyl{iid}"] = "{VINYL_TILE}"')
        musicdefs.append(f'GlobalMusic["VinylAlbum{iid}"] = "{VINYL_TILE}"')
        if side_b_path is not None:
            sounds.extend(
                [
                    f"\tsound Vinyl{iid}SideB",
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
                    f"\titem Vinyl{iid}SideB",
                    "\t{",
                    "\t\tItemType\t\t=\tbase:normal,",
                    "\t\tDisplayCategory = Entertainment,",
                    "\t\tWeight\t\t\t=\t0.02,",
                    f"\t\tIcon\t\t\t=\t{item_record_icon},",
                    f"\t\tDisplayName\t\t=\tVinyl {disp_script} (B-Side),",
                    f"\t\tWorldStaticModel = {module_name}.TMVinylrecord_{iid},",
                    "\t\tCanSpawn\t\t=\ttrue,",
                    "\t}",
                    "",
                ]
            )
            musicdefs.append(f'GlobalMusic["Vinyl{iid}SideB"] = "{VINYL_TILE}"')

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
    models.append("}")

    write(paths["scripts"] / f"{args.mod_id}_Vinyl_Sounds.txt", "\n".join(sounds))
    write(paths["scripts"] / f"{args.mod_id}_Vinyl_Items.txt", "\n".join(items))
    write(paths["scripts"] / f"{args.mod_id}_Vinyl_Models.txt", "\n".join(models))
    write(
        paths["lua_shared"] / f"{args.mod_id}_MusicDefs_Vinyl.lua",
        "\n".join(musicdefs) + "\n",
    )

    if random_assignments:
        _safe_console_print("")
        _safe_console_print("Random Vinyl Assignments")
        _safe_console_print("------------------------")
        for idx, (name, rec_n, alb_n) in enumerate(random_assignments, start=1):
            _safe_console_print(f"{idx:>2}. {name}: record {rec_n}, album {alb_n}")
    if args.custom_vinyls and any(
        name not in song_use_random_vinyl for name in [p.name for p in oggs]
    ):
        _safe_console_print("")
        _safe_console_print(f"Custom Vinyl Art Placement: {vinyl_art_placement}")

    for im in cover_cache.values():
        try:
            im.close()
        except Exception:
            pass
    for im in (
        t_item_album,
        t_item_record,
        t_item_record_inside_mask,
        t_item_record_inside_overlay,
        t_item_record_outside_mask,
        t_item_record_outside_overlay,
        t_item_record_outside_softlight,
        t_album,
        t_record,
        t_record_inside_mask,
        t_record_inside_overlay,
        t_record_outside_mask,
        t_record_outside_overlay,
        t_record_outside_softlight,
    ):
        if im is None:
            continue
        try:
            im.close()
        except Exception:
            pass

    prune_empty_dirs(paths["media"])
    return paths["root"]
