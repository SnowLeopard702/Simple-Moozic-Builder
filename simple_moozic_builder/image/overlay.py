"""Text overlay rendering for mod preview / workshop images.

Public API:
    _square_letterbox(src, out_size) -> Image.Image
    _load_overlay_font(size) -> ImageFont.ImageFont
    _wrap_text(draw, text, font, max_width, max_lines, truncate_with_ellipsis) -> list[str]
    _apply_mod_name_overlay(img, mod_name) -> Image.Image
    render_workshop_square_image(source, out_size, mod_name, add_name_overlay) -> Image.Image
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont


def _square_letterbox(src: Path, out_size: int) -> Image.Image:
    """Open image at src, letterbox it into a square, and resize to out_size x out_size."""
    with Image.open(src) as im:
        im = im.convert("RGBA")
        side = max(im.width, im.height)
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 255))
        x = (side - im.width) // 2
        y = (side - im.height) // 2
        canvas.paste(im, (x, y), im)
        return canvas.resize((out_size, out_size), Image.LANCZOS)


def _load_overlay_font(size: int) -> "ImageFont.ImageFont":
    """Return a TrueType font at the given size, falling back to the Pillow default."""
    candidates = [
        Path(r"C:\Windows\Fonts\segoeuib.ttf"),
        Path(r"C:\Windows\Fonts\arialbd.ttf"),
        Path(r"C:\Windows\Fonts\calibrib.ttf"),
        Path(r"C:\Windows\Fonts\impact.ttf"),
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
    ]
    for font_path in candidates:
        if font_path.exists():
            try:
                return ImageFont.truetype(str(font_path), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _wrap_text(
    draw: "ImageDraw.ImageDraw",
    text: str,
    font: "ImageFont.ImageFont",
    max_width: int,
    max_lines: Optional[int] = None,
    truncate_with_ellipsis: bool = False,
) -> list[str]:
    """Word-wrap text to fit within max_width pixels, optionally truncating with '...'."""
    words = text.strip().split()
    if not words:
        return [text.strip() or "Untitled"]

    lines: list[str] = []
    i = 0
    while i < len(words) and (max_lines is None or len(lines) < max_lines):
        line = words[i]
        i += 1
        while i < len(words):
            candidate = f"{line} {words[i]}"
            if draw.textlength(candidate, font=font) <= max_width:
                line = candidate
                i += 1
            else:
                break
        lines.append(line)

    if truncate_with_ellipsis and i < len(words) and lines:
        ell = "..."
        last = lines[-1]
        while last and draw.textlength(last + ell, font=font) > max_width:
            parts = last.split(" ")
            if len(parts) <= 1:
                last = last[:-1]
            else:
                last = " ".join(parts[:-1])
        lines[-1] = (last + ell).strip()

    return lines


def _apply_mod_name_overlay(img: Image.Image, mod_name: str) -> Image.Image:
    """Render the mod name as a right-aligned text overlay in the bottom-right quadrant."""
    out = img.convert("RGBA")
    draw = ImageDraw.Draw(out, "RGBA")
    w, h = out.size

    x0 = w // 2
    y0 = h // 2
    margin = max(8, w // 32)
    box = (x0 + margin // 2, y0 + margin // 2, w - margin, h - margin)

    text = (mod_name or "").strip() or "Untitled"
    inner = max(8, margin)
    max_w = max(24, (box[2] - box[0]) - inner * 2)
    max_h = max(20, (box[3] - box[1]) - inner * 2)

    stroke = max(2, h // 170)
    line_spacing = max(2, h // 128)
    lines: list[str] = [text]
    font: ImageFont.ImageFont = ImageFont.load_default()
    min_size = max(8, w // 40)
    for size in range(max(14, w // 9), min_size - 1, -1):
        trial_font = _load_overlay_font(size)
        trial_lines = _wrap_text(
            draw,
            text,
            trial_font,
            max_width=max_w,
            max_lines=None,
            truncate_with_ellipsis=False,
        )
        tb = draw.multiline_textbbox(
            (0, 0),
            "\n".join(trial_lines),
            font=trial_font,
            spacing=line_spacing,
            align="right",
            stroke_width=stroke,
        )
        tw = tb[2] - tb[0]
        th = tb[3] - tb[1]
        if tw <= max_w and th <= max_h:
            lines = trial_lines
            font = trial_font
            break
    else:
        # Last-resort fallback: clamp to a reasonable line count and ellipsize.
        fallback_font = _load_overlay_font(min_size)
        lines = _wrap_text(
            draw,
            text,
            fallback_font,
            max_width=max_w,
            max_lines=6,
            truncate_with_ellipsis=True,
        )
        font = fallback_font

    rendered = "\n".join(lines)
    bb = draw.multiline_textbbox(
        (0, 0),
        rendered,
        font=font,
        spacing=line_spacing,
        align="right",
        stroke_width=stroke,
    )
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    tx = box[2] - inner - tw
    ty = box[3] - inner - th
    lift = max(4, h // 64)
    ty = max(box[1] + inner, ty - lift)

    draw.multiline_text(
        (tx, ty),
        rendered,
        font=font,
        fill=(0, 0, 0, 245),
        spacing=line_spacing,
        align="right",
        stroke_width=stroke,
        stroke_fill=(255, 255, 255, 235),
    )
    return out


def render_workshop_square_image(
    source: Path,
    out_size: int,
    mod_name: str,
    add_name_overlay: bool = True,
) -> Image.Image:
    """Render a square workshop preview image from source, optionally adding a mod name overlay."""
    img = _square_letterbox(source, out_size)
    if add_name_overlay:
        img = _apply_mod_name_overlay(img, mod_name)
    return img
