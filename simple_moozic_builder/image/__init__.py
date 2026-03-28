"""Image subpackage — compositing, effects, cover helpers, overlay, and workshop images.

Public re-exports from this subpackage:
    _cover_crop, _cover_letterbox, _cover_square_resize
    _column_warp_trapezoid
    _red_key_dual_masks, _letterbox_square_image
    _clear_low_alpha_noise, _apply_softlight_rgba
    detect_template_mask_and_bbox, compose_with_template
    compose_item_album_with_skew, compose_record_with_mask_overlay
    _is_image_file, _collect_numbered_variants
    _validate_contiguous_variant_pool, _resolve_cover_choice, _save_hr_cover
    _square_letterbox, _load_overlay_font, _wrap_text
    _apply_mod_name_overlay, render_workshop_square_image
    write_workshop_images
"""

from .effects import (
    _cover_crop,
    _cover_letterbox,
    _cover_square_resize,
    _column_warp_trapezoid,
    _red_key_dual_masks,
    _letterbox_square_image,
    _clear_low_alpha_noise,
    _apply_softlight_rgba,
)
from .compositing import (
    detect_template_mask_and_bbox,
    compose_with_template,
    compose_item_album_with_skew,
    compose_record_with_mask_overlay,
)
from .cover import (
    _is_image_file,
    _collect_numbered_variants,
    _validate_contiguous_variant_pool,
    _resolve_cover_choice,
    _save_hr_cover,
)
from .overlay import (
    _square_letterbox,
    _load_overlay_font,
    _wrap_text,
    _apply_mod_name_overlay,
    render_workshop_square_image,
)
from .workshop import write_workshop_images

__all__ = [
    "_cover_crop",
    "_cover_letterbox",
    "_cover_square_resize",
    "_column_warp_trapezoid",
    "_red_key_dual_masks",
    "_letterbox_square_image",
    "_clear_low_alpha_noise",
    "_apply_softlight_rgba",
    "detect_template_mask_and_bbox",
    "compose_with_template",
    "compose_item_album_with_skew",
    "compose_record_with_mask_overlay",
    "_is_image_file",
    "_collect_numbered_variants",
    "_validate_contiguous_variant_pool",
    "_resolve_cover_choice",
    "_save_hr_cover",
    "_square_letterbox",
    "_load_overlay_font",
    "_wrap_text",
    "_apply_mod_name_overlay",
    "render_workshop_square_image",
    "write_workshop_images",
]
