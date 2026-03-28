"""Interactive CLI prompt helpers and argument parsers.

Provides small parsing utilities used both by the interactive CLI prompts
(where the user types answers) and by the build orchestrator (which receives
the same string values via config dicts or argparse Namespace attributes).

Public API:
    _parse_yes_no(value, default) -> bool
    _parse_vinyl_art_placement(value, default) -> str
"""

from __future__ import annotations


def _parse_yes_no(value: str, default: bool = True) -> bool:
    """Coerce a freeform yes/no string to bool.

    Accepts: y, yes, true, 1 (True); n, no, false, 0 (False).
    Empty string returns *default*.
    """
    raw = (value or "").strip().lower()
    if not raw:
        return default
    return raw in ("y", "yes", "true", "1")


def _parse_vinyl_art_placement(value: str, default: str = "inside") -> str:
    """Coerce a freeform placement string to 'inside' or 'outside'.

    Accepts: i, in, inside, center, inner → 'inside'
             o, out, outside, outer      → 'outside'
    Empty string returns *default*.
    """
    raw = (value or "").strip().lower()
    if not raw:
        return default
    if raw in ("i", "in", "inside", "center", "inner"):
        return "inside"
    if raw in ("o", "out", "outside", "outer"):
        return "outside"
    return default
