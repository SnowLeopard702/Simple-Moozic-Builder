"""Image compositing — template-based cover placement and record overlay composition.

Public API:
    detect_template_mask_and_bbox(template) -> tuple[Image.Image, tuple]
    compose_with_template(source, template, rotate_source_degrees) -> Image.Image
    compose_item_album_with_skew(source, template, ...) -> Image.Image
    compose_record_with_mask_overlay(source, mask_img, overlay_img, ...) -> Image.Image
"""

from __future__ import annotations

from typing import Optional

from PIL import Image, ImageChops, ImageEnhance

from .effects import (
    _cover_square_resize,
    _column_warp_trapezoid,
    _red_key_dual_masks,
    _letterbox_square_image,
    _clear_low_alpha_noise,
    _apply_softlight_rgba,
)


def detect_template_mask_and_bbox(
    template: Image.Image,
) -> "tuple[Image.Image, tuple[int, int, int, int]]":
    """Detect the fill mask and bounding box in a template image.

    Returns (mask, bbox) where mask is an 'L'-mode image and bbox is (x0, y0, x1, y1).
    Prefers dark (near-black opaque) pixels as the mask; falls back to non-transparent region.
    """
    tpl = template.convert("RGBA")
    w, h = tpl.size
    pix = tpl.load()
    mask = Image.new("L", (w, h), 0)
    mpx = mask.load()
    found = False
    for y in range(h):
        for x in range(w):
            r, g, b, a = pix[x, y]
            if a > 0 and max(r, g, b) <= 40:
                mpx[x, y] = 255
                found = True
    if found:
        return mask, mask.getbbox()
    alpha = tpl.split()[-1]
    non_trans = alpha.point(lambda a: 255 if a > 0 else 0)
    bbox = non_trans.getbbox()
    if bbox:
        return non_trans, bbox
    full = Image.new("L", (w, h), 255)
    return full, (0, 0, w, h)


def compose_with_template(
    source: Image.Image,
    template: Image.Image,
    rotate_source_degrees: float = 0.0,
) -> Image.Image:
    """Scale and centre-fit source inside the template mask region, compositing over the template."""
    tpl = template.convert("RGBA")
    mask, bbox = detect_template_mask_and_bbox(tpl)
    bx0, by0, bx1, by1 = bbox
    box_w = max(1, bx1 - bx0)
    box_h = max(1, by1 - by0)

    src = source.convert("RGBA")
    if rotate_source_degrees:
        src = src.rotate(rotate_source_degrees, resample=Image.BICUBIC, expand=True)
    scale = max(box_w / max(1, src.width), box_h / max(1, src.height))
    new_w = max(1, int(src.width * scale))
    new_h = max(1, int(src.height * scale))
    resized = src.resize((new_w, new_h), Image.LANCZOS)

    left = (new_w - box_w) // 2
    top = (new_h - box_h) // 2
    crop = resized.crop((left, top, left + box_w, top + box_h))

    fg = Image.new("RGBA", tpl.size, (0, 0, 0, 0))
    fg.paste(crop, (bx0, by0), crop)
    return Image.composite(fg, tpl, mask)


def compose_item_album_with_skew(
    source: Image.Image,
    template: Image.Image,
    target_w: int = 23,
    target_h: int = 32,
    bl_up_px: int = 9,
    tr_down_px: int = 9,
) -> Image.Image:
    """Square-resize source, apply trapezoid skew, then composite into the template mask region."""
    tpl = template.convert("RGBA")
    mask, bbox = detect_template_mask_and_bbox(tpl)
    bx0, by0, bx1, by1 = bbox
    box_w = max(1, bx1 - bx0)
    box_h = max(1, by1 - by0)

    # For album icon only: no letterbox, square-resize first, then warp.
    base = _cover_square_resize(source, target_w, target_h)
    skewed = _column_warp_trapezoid(base, bl_up_px=bl_up_px, tr_down_px=tr_down_px)

    fg = Image.new("RGBA", tpl.size, (0, 0, 0, 0))
    px = bx0 + (box_w - skewed.width) // 2
    py = by0 + (box_h - skewed.height) // 2
    fg.paste(skewed, (px, py), skewed)
    return Image.composite(fg, tpl, mask)


def compose_record_with_mask_overlay(
    source: Image.Image,
    mask_img: Image.Image,
    overlay_img: Image.Image,
    pixelate_to: Optional[int] = None,
    trim_darken_factor: float = (214.0 / 255.0),
    softlight_img: Optional[Image.Image] = None,
) -> Image.Image:
    """Composite source into the mask region of overlay_img with optional pixelate and softlight.

    Uses dual-key masking: magenta (#FF00FF) for main fill, cyan (#00FFFF) for darkened trim.
    Falls back to compose_with_template when no mask region is found.
    """
    base = Image.new("RGBA", overlay_img.size, (0, 0, 0, 0))
    main_mask, trim_mask = _red_key_dual_masks(mask_img)
    region_mask = ImageChops.lighter(main_mask, trim_mask)
    bbox = region_mask.getbbox()
    if not bbox:
        return compose_with_template(source, overlay_img)

    bx0, by0, bx1, by1 = bbox
    tw, th = bx1 - bx0, by1 - by0
    src = source.convert("RGBA")
    if pixelate_to is not None and pixelate_to > 0:
        # Build a tiny square colour sample, then scale up with nearest-neighbor
        # to keep blocky 6×6-like cover colours.
        sampled = _letterbox_square_image(src).resize(
            (pixelate_to, pixelate_to), Image.LANCZOS
        )
        sampled = ImageEnhance.Color(sampled).enhance(1.2)
        sampled = ImageEnhance.Brightness(sampled).enhance(1.08)
        crop = sampled.resize((tw, th), Image.NEAREST)
    else:
        # Use cover+crop fitting so non-square covers always fill the label region.
        scale = max(tw / max(1, src.width), th / max(1, src.height))
        nw = max(1, int(src.width * scale))
        nh = max(1, int(src.height * scale))
        resized = src.resize((nw, nh), Image.LANCZOS)
        cx = max(0, (nw - tw) // 2)
        cy = max(0, (nh - th) // 2)
        crop = resized.crop((cx, cy, cx + tw, cy + th))

    layer = Image.new("RGBA", overlay_img.size, (0, 0, 0, 0))
    layer.paste(crop, (bx0, by0), crop)

    base = Image.composite(layer, base, main_mask)
    if trim_mask.getbbox():
        mul = max(0, min(255, int(round(255.0 * trim_darken_factor))))
        gray_mul = Image.new("RGBA", layer.size, (mul, mul, mul, 255))
        dark_layer = ImageChops.multiply(layer, gray_mul)
        base = Image.composite(dark_layer, base, trim_mask)
    cleaned_overlay = _clear_low_alpha_noise(overlay_img, alpha_threshold=8)
    base.alpha_composite(cleaned_overlay)
    if softlight_img is not None:
        base = _apply_softlight_rgba(base, softlight_img)
    return base
