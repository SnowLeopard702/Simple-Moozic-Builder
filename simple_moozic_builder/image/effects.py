"""Image effects — crop, letterbox, warp, and blend operations.

Public API:
    _cover_crop(source, out_w, out_h) -> Image.Image
    _cover_letterbox(source, out_w, out_h) -> Image.Image
    _cover_square_resize(source, out_w, out_h) -> Image.Image
    _column_warp_trapezoid(source, bl_up_px, tr_down_px) -> Image.Image
    _red_key_dual_masks(mask_img) -> tuple[Image.Image, Image.Image]
    _letterbox_square_image(source) -> Image.Image
    _clear_low_alpha_noise(img, alpha_threshold) -> Image.Image
    _apply_softlight_rgba(base_img, softlight_img) -> Image.Image
"""

from __future__ import annotations

from PIL import Image, ImageChops


def _cover_crop(source: Image.Image, out_w: int, out_h: int) -> Image.Image:
    """Scale and centre-crop source to exactly (out_w x out_h), covering the full area."""
    src = source.convert("RGBA")
    scale = max(out_w / max(1, src.width), out_h / max(1, src.height))
    nw = max(1, int(src.width * scale))
    nh = max(1, int(src.height * scale))
    resized = src.resize((nw, nh), Image.LANCZOS)
    left = max(0, (nw - out_w) // 2)
    top = max(0, (nh - out_h) // 2)
    return resized.crop((left, top, left + out_w, top + out_h))


def _cover_letterbox(source: Image.Image, out_w: int, out_h: int) -> Image.Image:
    """Scale source to fit within (out_w x out_h) with black letterbox bars."""
    src = source.convert("RGBA")
    scale = min(out_w / max(1, src.width), out_h / max(1, src.height))
    nw = max(1, int(src.width * scale))
    nh = max(1, int(src.height * scale))
    resized = src.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 255))
    x = (out_w - nw) // 2
    y = (out_h - nh) // 2
    canvas.paste(resized, (x, y), resized)
    return canvas


def _cover_square_resize(source: Image.Image, out_w: int, out_h: int) -> Image.Image:
    """Stretch source to square first (non-letterboxed), then resize to (out_w x out_h)."""
    src = source.convert("RGBA")
    side = max(1, max(src.width, src.height))
    sq = src.resize((side, side), Image.LANCZOS)
    return sq.resize((out_w, out_h), Image.LANCZOS)


def _column_warp_trapezoid(
    source: Image.Image, bl_up_px: int, tr_down_px: int
) -> Image.Image:
    """Apply a trapezoidal column warp to source.

    - top-left stays in place
    - bottom-left moves up by bl_up_px
    - top-right moves down by tr_down_px
    - bottom-right stays in place
    """
    src = source.convert("RGBA")
    w, h = src.size
    if w <= 1 or h <= 1:
        return src

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    max_x = max(1, w - 1)
    for x in range(w):
        t = x / max_x
        top_y = tr_down_px * t
        bottom_y = (h - 1 - bl_up_px) * (1.0 - t) + (h - 1) * t
        # Use floor/ceil bounds to avoid subpixel rounding holes along edges.
        y0 = int(top_y // 1)
        y1 = int(-(-bottom_y // 1))  # ceil for positive values without importing math
        band_h = y1 - y0 + 1
        if band_h <= 0:
            continue
        col = src.crop((x, 0, x + 1, h)).resize((1, band_h), Image.BICUBIC)
        out.paste(col, (x, y0), col)
    return out


def _red_key_dual_masks(mask_img: Image.Image) -> tuple[Image.Image, Image.Image]:
    """Extract main (#FF00FF magenta) and trim (#00FFFF cyan) alpha masks from mask_img."""
    src = mask_img.convert("RGBA")
    w, h = src.size
    main_mask = Image.new("L", (w, h), 0)
    trim_mask = Image.new("L", (w, h), 0)
    spx = src.load()
    mpx = main_mask.load()
    tpx = trim_mask.load()
    main_targets = [(0xFF, 0x00, 0xFF)]
    trim_targets = [(0x00, 0xFF, 0xFF)]
    main_tol = 24
    trim_tol = 24
    for y in range(h):
        for x in range(w):
            r, g, b, a = spx[x, y]
            # Ignore near-transparent antialias fringe noise in key masks.
            if a < 8:
                continue
            d_trim = min(
                abs(r - tr) + abs(g - tg) + abs(b - tb) for tr, tg, tb in trim_targets
            )
            d_main = min(
                abs(r - tr) + abs(g - tg) + abs(b - tb) for tr, tg, tb in main_targets
            )
            if d_trim <= trim_tol:
                tpx[x, y] = max(tpx[x, y], a)
            elif d_main <= main_tol:
                mpx[x, y] = max(mpx[x, y], a)
    return main_mask, trim_mask


def _letterbox_square_image(source: Image.Image) -> Image.Image:
    """Letterbox source into a black square canvas with side = max(width, height)."""
    src = source.convert("RGBA")
    side = max(src.width, src.height)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 255))
    x = (side - src.width) // 2
    y = (side - src.height) // 2
    canvas.paste(src, (x, y), src)
    return canvas


def _clear_low_alpha_noise(img: Image.Image, alpha_threshold: int = 8) -> Image.Image:
    """Zero out pixels with alpha below alpha_threshold to remove antialias fringe noise."""
    out = img.convert("RGBA")
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < alpha_threshold:
                px[x, y] = (0, 0, 0, 0)
    return out


def _apply_softlight_rgba(
    base_img: Image.Image, softlight_img: Image.Image
) -> Image.Image:
    """Blend softlight_img over base_img using soft-light compositing, respecting alpha."""
    base = base_img.convert("RGBA")
    soft = softlight_img.convert("RGBA")
    if soft.size != base.size:
        soft = soft.resize(base.size, Image.LANCZOS)
    blended_rgb = ImageChops.soft_light(base.convert("RGB"), soft.convert("RGB"))
    br, bg, bb = blended_rgb.split()
    ba = base.split()[-1]
    blended = Image.merge("RGBA", (br, bg, bb, ba))
    sa = soft.split()[-1]
    if sa.getbbox():
        return Image.composite(blended, base, sa)
    return blended
