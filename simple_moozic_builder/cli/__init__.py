"""Command-line interface."""

from .interactive import (
    _parse_yes_no,
    _parse_vinyl_art_placement,
    _is_image_file,
    _resolve_cover_choice,
    _prompt_path,
    _prompt_text,
)
from .main import parse_args, main

__all__ = [
    "_parse_yes_no",
    "_parse_vinyl_art_placement",
    "_is_image_file",
    "_resolve_cover_choice",
    "_prompt_path",
    "_prompt_text",
    "parse_args",
    "main",
]
