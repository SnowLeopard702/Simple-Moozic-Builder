"""Command-line interface.

Note: ``parse_args`` and ``main`` are intentionally NOT re-exported here to
avoid a circular import (cli.main imports from build, which imports from
cli.interactive).  Import them directly from ``cli.main`` when needed.
"""

from .interactive import (
    _parse_yes_no,
    _parse_vinyl_art_placement,
    _is_image_file,
    _resolve_cover_choice,
    _prompt_path,
    _prompt_text,
)

__all__ = [
    "_parse_yes_no",
    "_parse_vinyl_art_placement",
    "_is_image_file",
    "_resolve_cover_choice",
    "_prompt_path",
    "_prompt_text",
]
