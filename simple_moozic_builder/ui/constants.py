"""UI-level constants shared between app.py and its mixin modules.

Extracted here to avoid circular imports when mixin modules need these
values at import time.
"""

from __future__ import annotations

STATE_SCHEMA_VERSION = 1
LAST_STATE_FILENAME = ".smb_last_state.json"
LAST_MIX_STATE_FILENAME = ".smb_last_mix_state.json"
RECENT_LIST_FILENAME = ".smb_recent.json"
RECENT_LIMIT = 20
MAX_PREVIEW_TILES = 80

KEYCODE_A = 65
KEYCODE_S = 83
KEYCODE_O = 79
