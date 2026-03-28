"""Smoke test — verify SimpleMoozicBuilderUI composition and mixin method presence.

Checks that all public methods from each mixin are present on the final class
without instantiating any Tk window (safe for headless CI).
"""

from __future__ import annotations


def test_simplified_moozic_builder_ui_imports() -> None:
    """SimpleMoozicBuilderUI can be imported without error."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    assert SimpleMoozicBuilderUI is not None


def test_mixin_classes_importable() -> None:
    """All mixin modules are importable independently."""
    from simple_moozic_builder.ui.audio_preview_mixin import AudioPreviewMixin
    from simple_moozic_builder.ui.workshop_mixin import WorkshopOutputMixin
    from simple_moozic_builder.ui.session_mixin import SessionPersistenceMixin
    from simple_moozic_builder.ui.tree_events_mixin import TreeEventsMixin
    from simple_moozic_builder.ui.build_mixin import BuildPipelineMixin
    from simple_moozic_builder.ui.layout_mixin import LayoutMixin
    from simple_moozic_builder.ui.song_table_mixin import SongTableMixin
    from simple_moozic_builder.ui.mix_builder import MixBuilderPopup

    for cls in (
        AudioPreviewMixin,
        WorkshopOutputMixin,
        SessionPersistenceMixin,
        TreeEventsMixin,
        BuildPipelineMixin,
        LayoutMixin,
        SongTableMixin,
        MixBuilderPopup,
    ):
        assert cls is not None


def test_all_mixin_bases_present() -> None:
    """SimpleMoozicBuilderUI inherits from all expected mixin classes."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI
    from simple_moozic_builder.ui.audio_preview_mixin import AudioPreviewMixin
    from simple_moozic_builder.ui.workshop_mixin import WorkshopOutputMixin
    from simple_moozic_builder.ui.session_mixin import SessionPersistenceMixin
    from simple_moozic_builder.ui.tree_events_mixin import TreeEventsMixin
    from simple_moozic_builder.ui.build_mixin import BuildPipelineMixin
    from simple_moozic_builder.ui.layout_mixin import LayoutMixin
    from simple_moozic_builder.ui.song_table_mixin import SongTableMixin

    for mixin in (
        AudioPreviewMixin,
        WorkshopOutputMixin,
        SessionPersistenceMixin,
        TreeEventsMixin,
        BuildPipelineMixin,
        LayoutMixin,
        SongTableMixin,
    ):
        assert issubclass(SimpleMoozicBuilderUI, mixin), (
            f"SimpleMoozicBuilderUI should inherit from {mixin.__name__}"
        )


def test_audio_preview_mixin_methods_present() -> None:
    """AudioPreviewMixin public methods are present on the composed class."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    expected = [
        "stop_preview",
        "start_preview_for_row",
        "_stop_audio_handle",
        "_start_audio_preview",
        "_active_preview_backend_name",
        "_preview_unavailable_message",
    ]
    for name in expected:
        assert hasattr(SimpleMoozicBuilderUI, name), (
            f"AudioPreviewMixin method {name!r} missing from SimpleMoozicBuilderUI"
        )


def test_workshop_mixin_methods_present() -> None:
    """WorkshopOutputMixin public methods are present on the composed class."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    expected = [
        "copy_to_workshop",
        "open_output_folder",
        "_resolve_workshop_dir",
        "_detect_default_workshop_dir",
    ]
    for name in expected:
        assert hasattr(SimpleMoozicBuilderUI, name), (
            f"WorkshopOutputMixin method {name!r} missing from SimpleMoozicBuilderUI"
        )


def test_session_mixin_methods_present() -> None:
    """SessionPersistenceMixin public methods are present on the composed class."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    expected = [
        "menu_save",
        "menu_save_as",
        "menu_load",
        "_save_last_session_state",
        "_load_last_session_state",
        "_state_file",
        "_load_recent_projects",
        "_save_recent_projects",
        "_push_recent_project",
        "_refresh_recent_menu",
    ]
    for name in expected:
        assert hasattr(SimpleMoozicBuilderUI, name), (
            f"SessionPersistenceMixin method {name!r} missing from SimpleMoozicBuilderUI"
        )


def test_tree_events_mixin_methods_present() -> None:
    """TreeEventsMixin public methods are present on the composed class."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    expected = [
        "on_tree_select",
        "on_tree_double_click",
        "on_tree_right_click",
        "on_tree_click",
        "on_tree_motion",
        "on_tree_leave",
        "on_tree_release",
        "on_tree_select_all",
        "begin_inline_song_rename",
        "_show_hover_tip",
        "_hide_hover_tip",
    ]
    for name in expected:
        assert hasattr(SimpleMoozicBuilderUI, name), (
            f"TreeEventsMixin method {name!r} missing from SimpleMoozicBuilderUI"
        )


def test_build_pipeline_mixin_methods_present() -> None:
    """BuildPipelineMixin public methods are present on the composed class."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    expected = [
        "build_pack",
        "convert_audio",
        "_build_config",
        "_preflight",
        "_compute_generation_counts",
        "_add_preview_tile",
        "_pick_default_preview_asset",
    ]
    for name in expected:
        assert hasattr(SimpleMoozicBuilderUI, name), (
            f"BuildPipelineMixin method {name!r} missing from SimpleMoozicBuilderUI"
        )


def test_song_table_mixin_methods_present() -> None:
    """SongTableMixin public methods are present on the composed class."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    expected = [
        "_song_status_for_paths",
        "_register_linked_song",
        "_move_song_to_bottom",
        "add_song_files",
        "_move_selected_rows",
        "move_selected_songs_up",
        "move_selected_songs_down",
        "open_selected_file_location",
        "clear_selected_posters",
        "clear_selected_b_sides",
        "convert_selected_songs",
        "remove_selected_songs",
        "manual_refresh_songs",
        "refresh_songs",
        "_fuzzy_match",
        "_visible_rows",
        "on_filter_change",
        "_selected_keys",
        "_redraw_tree",
        "apply_global_vinyl_mask",
        "toggle_global_vinyl_mask",
        "_refresh_global_vinyl_mask_button",
        "sort_by_column",
        "bulk_set",
        "_refresh_bulk_switches",
    ]
    for name in expected:
        assert hasattr(SimpleMoozicBuilderUI, name), (
            f"SongTableMixin method {name!r} missing from SimpleMoozicBuilderUI"
        )


def test_layout_mixin_methods_present() -> None:
    """LayoutMixin public methods are present on the composed class."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    expected = [
        "_build_layout",
        "_build_menu_bar",
    ]
    for name in expected:
        assert hasattr(SimpleMoozicBuilderUI, name), (
            f"LayoutMixin method {name!r} missing from SimpleMoozicBuilderUI"
        )


def test_composition_root_methods_present() -> None:
    """Methods that live directly in app.py (composition root) are present."""
    from simple_moozic_builder.ui.app import SimpleMoozicBuilderUI

    expected = [
        "__init__",
        "_load_ui_icon",
        "_bind_shortcuts",
        "on_close",
        "report_callback_exception",
        "_apply_window_icon",
        "_guard_popup_default_ctk_icon_reset",
        "_update_selection_status_hint",
        "_audio_file_dialog_initial_dir",
        "_image_file_dialog_initial_dir",
        "open_song_builder_popup",
        "_pick_active_audio_dir",
        "pick_audio_source",
        "_refresh_audio_source_button_text",
        "pick_poster",
        "on_poster_preview_right_click",
        "clear_workshop_poster",
        "_update_top_poster_preview",
        "apply_poster_to_all",
        "apply_default_to_all",
        "clear_preview",
    ]
    for name in expected:
        assert hasattr(SimpleMoozicBuilderUI, name), (
            f"Composition root method {name!r} missing from SimpleMoozicBuilderUI"
        )
