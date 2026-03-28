# DECOMPOSE.md -- Living Reference for ui/app.py Decomposition

**Branch**: `feature/decompose-app-ui`
**Parent**: `feature/refactor`
**Plan**: `prd.json` (machine-readable story definitions)

---

## Objective

`simple_moozic_builder/ui/app.py` is 2855 lines containing a single class
(`SimpleMoozicBuilderUI`) with 103 methods. Every other subpackage was extracted
in the prior refactor, but the UI layer was left intact because its methods share
heavily entangled mutable state (Tk variables, widget references, track data).

This effort decomposes app.py into focused modules using **mixin classes** for
groups that need `self` access and a **standalone CTkToplevel subclass** for the
Mix Builder popup. The goal is to reduce app.py to a ~500-line composition root
while keeping every feature working.

---

## Current State

### File map (before decomposition)

```
simple_moozic_builder/
  ui/
    __init__.py          # re-exports SimpleMoozicBuilderUI
    app.py               # 2855 lines, 103 methods  <-- TARGET
    audio_preview.py     # _MiniAudioPreviewHandle (67 lines, already extracted)
    crash_log.py         # _write_crash_log, _enable_fatal_fault_log
    tooltip.py           # Tooltip widget
```

### Class shape

`SimpleMoozicBuilderUI(ctk.CTk)` — a single CustomTkinter window class.

Key shared instance attributes (set in `__init__`, lines 72-161):

| Attribute | Type | Used by |
|---|---|---|
| `track_rows` | `list[dict]` | refresh_songs, tree events, build, session |
| `track_settings` | `dict[str, dict]` | nearly everything |
| `excluded_oggs` | `set[str]` | refresh_songs, session, song management |
| `mod_id_var` | `tk.StringVar` | build config, session snapshot |
| `parent_mod_var` | `tk.StringVar` | build config, session snapshot |
| `name_var` | `tk.StringVar` | build config, poster preview, session |
| `author_var` | `tk.StringVar` | build config, session |
| `poster_path` | `Path \| None` | poster picker, build config, session |
| `audio_dir_active` | `Path` | refresh_songs, convert, build, session |
| `status_var` | `tk.StringVar` | nearly everything (status bar text) |
| `tree` | `ttk.Treeview` | tree events, redraw, filter |
| `preview_proc` | `object \| None` | audio preview only |
| `preview_backend` | `str` | audio preview only |
| `preview_ffplay` | `str \| None` | audio preview only |
| `final_output_dir` | `Path \| None` | build, workshop output |
| `out_dir` | `Path` | build, workshop output |
| `workshop_dir_override` | `Path \| None` | workshop output, session |
| `preview_scroll` | `CTkScrollableFrame` | build pipeline (preview tiles) |
| `preview_images` | `list[CTkImage]` | build pipeline |
| `build_progress_var` | `tk.DoubleVar` | build pipeline |

### Method clusters (from dependency analysis)

| Cluster | Methods | Lines | Self attrs | Coupling |
|---|---|---|---|---|
| audio_preview | 6 | 83 | 10 | low |
| workshop_output | 4 | 102 | 6 | low |
| session_persistence | 20 | 251 | 41 | high (self-contained) |
| tree_events | 14 | 285 | 30 | high |
| build_pipeline | 7 | 268 | 30 | high |
| mix_builder_popup | 1 | 547 | 26 | medium |

---

## Target Architecture (after decomposition)

```
simple_moozic_builder/
  ui/
    __init__.py                # re-exports SimpleMoozicBuilderUI (unchanged)
    app.py                     # ~500 lines: __init__, _build_layout, composition root
    audio_preview.py           # _MiniAudioPreviewHandle (unchanged, already existed)
    audio_preview_mixin.py     # NEW: AudioPreviewMixin (6 methods, ~90 lines)
    workshop_mixin.py          # NEW: WorkshopOutputMixin (4 methods, ~110 lines)
    session_mixin.py           # NEW: SessionPersistenceMixin (20 methods, ~270 lines)
    tree_events_mixin.py       # NEW: TreeEventsMixin (14 methods, ~300 lines)
    build_mixin.py             # NEW: BuildPipelineMixin (7 methods, ~280 lines)
    mix_builder.py             # NEW: MixBuilderPopup(ctk.CTkToplevel) (~560 lines)
    crash_log.py               # (unchanged)
    tooltip.py                 # (unchanged)
```

Final class declaration in app.py:

```python
class SimpleMoozicBuilderUI(
    AudioPreviewMixin,
    WorkshopOutputMixin,
    SessionPersistenceMixin,
    TreeEventsMixin,
    BuildPipelineMixin,
    ctk.CTk,
):
    ...
```

---

## Conventions (must be followed by every story)

### Mixin file structure

Every mixin file must follow this template:

```python
"""<One-line description>.

Mixin for SimpleMoozicBuilderUI. Expects the host class to provide
the following instance attributes (set in __init__):

    self.status_var: tk.StringVar
    self.track_rows: list[dict]
    ...

Public API:
    <list of public methods>
"""

from __future__ import annotations

import ...
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path
    # Add any type-only imports here to avoid circular deps


class <Name>Mixin:
    """<One-line description>."""

    # Methods go here. No __init__. No super().__init__().
    # All methods use `self` exactly as they did in app.py.
    ...
```

Key rules:
- **No `__init__`** in mixins. All state is owned by `SimpleMoozicBuilderUI.__init__`.
- **TYPE_CHECKING imports** for anything that would create circular deps.
- **Module docstring** must list every `self.*` attribute the mixin reads or writes.
- **No new instance attributes**. Mixins use existing attrs only.
- Preserve exact method signatures and return types.
- Preserve all existing comments.

### MixBuilderPopup (standalone class)

```python
class MixBuilderPopup(ctk.CTkToplevel):
    def __init__(self, parent: SimpleMoozicBuilderUI):
        super().__init__(parent)
        self._app = parent  # reference to parent for shared state
        ...
```

Access parent state through `self._app.audio_dir_active`, etc.
Convert inner closures to methods on the class.

### Test file structure

Each extracted module gets a test file:

```
tests/unit/test_<module_name>.py
```

Tests should:
- Test the extracted logic in isolation where possible.
- Mock Tk variables/widgets using simple stubs or `unittest.mock`.
- NOT require a running Tk mainloop (use `@pytest.fixture` stubs).
- Follow the existing test conventions in `tests/conftest.py`.

### Import updates in app.py

When methods move out, app.py must:
1. Add the mixin import at the top.
2. Add the mixin to the class inheritance list.
3. Delete the method bodies.
4. NOT leave stubs or delegates (the mixin provides the method via MRO).

### Commit convention

One commit per story:
```
refactor(ui): US-NNN — <short description>
```

Example:
```
refactor(ui): US-001 — extract AudioPreviewMixin from app.py
```

---

## Execution Order and Dependencies

```
US-001 (audio preview)  ──┐
US-002 (workshop)        ──┼── independent, can run in parallel
US-003 (session)         ──┘
                            │
US-004 (tree events)     ───┤  depends on US-001 (calls stop_preview)
US-005 (build pipeline)  ───┤  depends on US-001 (calls stop_preview via convert)
US-006 (mix builder)     ───┘  depends on US-001 (uses audio preview methods)
                            │
US-007 (final cleanup)   ───── depends on all above
```

### Per-story checklist (copy into commit message or PR)

```
- [ ] Methods moved to target file
- [ ] Mixin/class docstring lists expected self attrs
- [ ] app.py updated: import added, mixin in class bases, methods deleted
- [ ] ui/__init__.py unchanged (still exports SimpleMoozicBuilderUI)
- [ ] All existing tests pass: python3 -m pytest --tb=short -q
- [ ] New test file added: tests/unit/test_<module>.py
- [ ] Manual smoke: python simple_moozic_builder_ui.py launches clean
```

---

## Verification Commands

```bash
# Run full test suite (must pass after every story)
python3 -m pytest --tb=short -q

# Count lines in app.py (track reduction)
wc -l simple_moozic_builder/ui/app.py

# Verify import chain still works
python3 -c "from simple_moozic_builder.ui import SimpleMoozicBuilderUI; print('OK')"

# Verify CLI entry point
python3 -m simple_moozic_builder --help

# Smoke test GUI launch (manual, close immediately)
python3 simple_moozic_builder_ui.py
```

---

## Progress Tracker

Update this section after completing each story.

| Story | Status | Commit | app.py lines after | New file | Tests added |
|---|---|---|---|---|---|
| US-001 | done | `c86ed2b` | 2395 | audio_preview_mixin.py | test_audio_preview_mixin.py |
| US-002 | done | `c86ed2b` | 2395 | workshop_mixin.py | test_workshop_mixin.py |
| US-003 | done | `c86ed2b` | 2395 | session_mixin.py | test_session_mixin.py |
| US-004 | done | `e836167` | 2046 | tree_events_mixin.py | test_tree_events_mixin.py |
| US-005 | done | `0c50167` | 1773 | build_mixin.py | test_build_mixin.py |
| US-006 | done | `fc3703b` | 1229 | mix_builder.py | test_mix_builder.py |
| US-007 | done | `9b9075e` | 486 | layout_mixin.py, song_table_mixin.py | test_ui_composition.py |

---

## Context for Downstream Agents

If you are an agent picking up a story from this plan:

1. **Read this file first.** It is the single source of truth for conventions, file
   locations, and current progress. Check the Progress Tracker above to know what
   has already been completed.

2. **Read `prd.json`** for your specific story's `methods_to_extract`, `target_file`,
   `acceptance_criteria`, and `test_plan`.

3. **Read `simple_moozic_builder/ui/app.py`** — but only the methods listed in your
   story. Use line ranges from the analysis below to jump directly:

   | Method | Lines |
   |---|---|
   | `__init__` | 72-161 |
   | `_load_ui_icon` | 163-197 |
   | `_build_layout` | 199-546 |
   | `_build_menu_bar` | 548-569 |
   | `_bind_shortcuts` | 571-576 |
   | `_on_ctrl_s` | 578-580 |
   | `_on_ctrl_o` | 582-584 |
   | `_is_key` | 586-589 |
   | `_on_ctrl_keypress` | 591-596 |
   | `_on_tree_ctrl_key` | 598-601 |
   | `_state_file` | 603-604 |
   | `_recent_file` | 606-607 |
   | `_saves_root` | 609-612 |
   | `_pack_saves_root` | 614-617 |
   | `_mix_saves_root` | 619-622 |
   | `_mix_state_file` | 624-625 |
   | `_project_snapshot` | 627-650 |
   | `_apply_snapshot` | 652-730 |
   | `_load_recent_projects` | 732-744 |
   | `_save_recent_projects` | 746-754 |
   | `_push_recent_project` | 756-762 |
   | `_refresh_recent_menu` | 764-775 |
   | `_write_project_file` | 777-790 |
   | `_read_project_file` | 792-804 |
   | `menu_save` | 806-810 |
   | `menu_save_as` | 812-825 |
   | `menu_load` | 827-839 |
   | `_load_from_path` | 841-848 |
   | `_save_last_session_state` | 850-857 |
   | `_load_last_session_state` | 859-872 |
   | `on_close` | 874-884 |
   | `_update_selection_status_hint` | 886-908 |
   | `_audio_file_dialog_initial_dir` | 910-915 |
   | `_image_file_dialog_initial_dir` | 917-922 |
   | `_song_status_for_paths` | 924-936 |
   | `_register_linked_song` | 938-960 |
   | `_move_song_to_bottom` | 962-975 |
   | `add_song_files` | 977-999 |
   | `_move_selected_rows` | 1001-1021 |
   | `move_selected_songs_up` | 1023-1024 |
   | `move_selected_songs_down` | 1026-1027 |
   | `open_selected_file_location` | 1029-1051 |
   | `clear_selected_posters` | 1053-1060 |
   | `clear_selected_b_sides` | 1062-1069 |
   | `convert_selected_songs` | 1071-1097 |
   | `remove_selected_songs` | 1099-1110 |
   | `open_song_builder_popup` | 1112-1658 |
   | `_pick_active_audio_dir` | 1660-1666 |
   | `pick_audio_source` | 1668-1680 |
   | `_refresh_audio_source_button_text` | 1682-1684 |
   | `pick_poster` | 1686-1697 |
   | `on_poster_preview_right_click` | 1699-1706 |
   | `clear_workshop_poster` | 1708-1717 |
   | `_update_top_poster_preview` | 1719-1742 |
   | `manual_refresh_songs` | 1744-1745 |
   | `refresh_songs` | 1747-1812 |
   | `_fuzzy_match` | 1814-1827 |
   | `_visible_rows` | 1829-1839 |
   | `on_filter_change` | 1841-1842 |
   | `_selected_keys` | 1844-1848 |
   | `_redraw_tree` | 1850-1904 |
   | `on_tree_select` | 1906-1910 |
   | `on_tree_click` | 1912-2000 |
   | `_defer_native_dialog` | 2002-2017 |
   | `on_tree_double_click` | 2019-2028 |
   | `begin_inline_song_rename` | 2030-2116 |
   | `_start_audio_preview` | 2118-2136 |
   | `_stop_audio_handle` | 2138-2151 |
   | `_preview_unavailable_message` | 2153-2166 |
   | `_active_preview_backend_name` | 2168-2173 |
   | `start_preview_for_row` | 2175-2201 |
   | `stop_preview` | 2203-2205 |
   | `on_tree_release` | 2207-2209 |
   | `on_tree_motion` | 2211-2219 |
   | `on_tree_leave` | 2221-2223 |
   | `_show_hover_tip` | 2225-2242 |
   | `_hide_hover_tip` | 2244-2250 |
   | `report_callback_exception` | 2252-2261 |
   | `_apply_window_icon` | 2263-2286 |
   | `_guard_popup_default_ctk_icon_reset` | 2288-2305 |
   | `on_tree_right_click` | 2307-2333 |
   | `on_delete_key` | 2335-2337 |
   | `on_tree_select_all` | 2339-2342 |
   | `apply_global_vinyl_mask` | 2344-2352 |
   | `toggle_global_vinyl_mask` | 2354-2357 |
   | `_refresh_global_vinyl_mask_button` | 2359-2364 |
   | `sort_by_column` | 2366-2389 |
   | `bulk_set` | 2391-2398 |
   | `_refresh_bulk_switches` | 2400-2410 |
   | `apply_poster_to_all` | 2412-2419 |
   | `apply_default_to_all` | 2421-2425 |
   | `convert_audio` | 2427-2486 |
   | `_preflight` | 2488-2502 |
   | `_compute_generation_counts` | 2504-2515 |
   | `_build_config` | 2517-2561 |
   | `_pick_default_preview_asset` | 2563-2590 |
   | `_add_preview_tile` | 2592-2653 |
   | `build_pack` | 2655-2700 |
   | `clear_preview` | 2702-2749 |
   | `open_output_folder` | 2751-2759 |
   | `_detect_default_workshop_dir` | 2761-2772 |
   | `_resolve_workshop_dir` | 2774-2804 |
   | `copy_to_workshop` | 2806-2855 |

4. **After completing your story**, update the Progress Tracker table above with
   the commit hash, resulting app.py line count, and test file name. This is how
   the next agent knows the current state.

5. **Do not modify methods outside your story scope.** If you discover a bug or
   improvement opportunity in another cluster, note it in a comment at the bottom
   of this file under "Deferred Notes" -- do not fix it.

---

## Deferred Notes

(Agents: append observations here during execution. Do not act on them.)
