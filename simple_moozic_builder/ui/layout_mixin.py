"""Layout construction mixin for SimpleMoozicBuilderUI.

Mixin for SimpleMoozicBuilderUI. Expects the host class to provide
the following instance attributes (set in __init__):

    self.mod_id_var: tk.StringVar
    self.parent_mod_var: tk.StringVar
    self.name_var: tk.StringVar
    self.author_var: tk.StringVar
    self.poster_add_name_var: tk.BooleanVar
    self.poster_var: tk.StringVar
    self.audio_status_var: tk.StringVar
    self.filter_var: tk.StringVar
    self.status_var: tk.StringVar
    self.build_progress_var: tk.DoubleVar
    self.bulk_cassette_var: tk.BooleanVar
    self.bulk_vinyl_var: tk.BooleanVar
    self.cassette_switch_icon: ctk.CTkImage | None
    self.vinyl_switch_icon: ctk.CTkImage | None

Public API:
    _build_layout() -> None
    _build_menu_bar() -> None
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

try:
    import customtkinter as ctk
except Exception:  # pragma: no cover
    raise

from .tooltip import Tooltip

if TYPE_CHECKING:
    from .app import SimpleMoozicBuilderUI


class LayoutMixin:
    """Builds the main window layout and menu bar for SimpleMoozicBuilderUI."""

    def _build_layout(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        self._build_menu_bar()

        root = ctk.CTkFrame(self)
        root.pack(fill="both", expand=True, padx=12, pady=12)

        left = ctk.CTkFrame(root)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        right = ctk.CTkFrame(root, width=500)
        right.pack(side="right", fill="both", padx=(8, 0))
        right.pack_propagate(False)

        form = ctk.CTkFrame(left)
        form.pack(fill="x", padx=8, pady=12)

        form_grid = ctk.CTkFrame(form, fg_color="transparent")
        form_grid.pack(fill="x", padx=10, pady=6)
        form_grid.grid_columnconfigure(0, minsize=120)
        form_grid.grid_columnconfigure(1, weight=1)
        form_grid.grid_columnconfigure(2, minsize=96)
        form_grid.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(form_grid, text="Mod ID", width=120, anchor="w").grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )
        ctk.CTkEntry(form_grid, textvariable=self.mod_id_var).grid(  # type: ignore[attr-defined]
            row=0, column=1, sticky="ew", pady=(0, 8)
        )
        ctk.CTkLabel(form_grid, text="Parent Mod", width=96, anchor="w").grid(
            row=0, column=2, sticky="w", padx=(16, 0), pady=(0, 8)
        )
        ctk.CTkEntry(form_grid, textvariable=self.parent_mod_var).grid(  # type: ignore[attr-defined]
            row=0, column=3, sticky="ew", pady=(0, 8)
        )

        ctk.CTkLabel(form_grid, text="Name", width=120, anchor="w").grid(
            row=1, column=0, sticky="w", pady=(0, 8)
        )
        ctk.CTkEntry(form_grid, textvariable=self.name_var).grid(  # type: ignore[attr-defined]
            row=1, column=1, sticky="ew", pady=(0, 8)
        )
        ctk.CTkLabel(form_grid, text="Author", width=96, anchor="w").grid(
            row=1, column=2, sticky="w", padx=(16, 0), pady=(0, 8)
        )
        author_entry = ctk.CTkEntry(form_grid, textvariable=self.author_var)  # type: ignore[attr-defined]
        author_entry.grid(row=1, column=3, sticky="ew", pady=(0, 8))
        Tooltip(author_entry, "Comma-separated authors for mod.info")

        ctk.CTkLabel(form_grid, text="Workshop Poster", width=120, anchor="w").grid(
            row=2, column=0, sticky="w"
        )
        poster_row = ctk.CTkFrame(form_grid, fg_color="transparent")
        poster_row.grid(row=2, column=1, rowspan=2, sticky="nsw")
        self.poster_top_preview = ctk.CTkButton(  # type: ignore[attr-defined]
            poster_row,
            text="",
            width=84,
            height=80,
            corner_radius=6,
            border_width=1,
            fg_color=("#2f3742", "#2f3742"),
            hover_color=("#3a4250", "#3a4250"),
            command=self.pick_poster,  # type: ignore[attr-defined]
        )
        self.poster_top_preview.pack(side="left", padx=(0, 8), pady=2)  # type: ignore[attr-defined]
        self.poster_top_preview.bind("<Button-3>", self.on_poster_preview_right_click)  # type: ignore[attr-defined]
        ctk.CTkLabel(poster_row, textvariable=self.poster_var, anchor="w").pack(  # type: ignore[attr-defined]
            side="left"
        )
        self.poster_add_name_checkbox = ctk.CTkCheckBox(  # type: ignore[attr-defined]
            poster_row,
            text="",
            width=20,
            variable=self.poster_add_name_var,  # type: ignore[attr-defined]
            command=lambda: self._update_top_poster_preview(self.poster_path),  # type: ignore[attr-defined]
        )
        self.poster_add_name_checkbox.pack(side="left", padx=(8, 0))  # type: ignore[attr-defined]
        Tooltip(self.poster_add_name_checkbox, "Add Name to Poster (Workshop Only)")  # type: ignore[attr-defined]

        ctk.CTkLabel(form_grid, text=".ogg Output:", width=96, anchor="w").grid(
            row=2, column=2, sticky="w", padx=(16, 0)
        )
        self.audio_source_button = ctk.CTkButton(  # type: ignore[attr-defined]
            form_grid,
            text=self.audio_status_var.get(),  # type: ignore[attr-defined]
            width=180,
            command=self.pick_audio_source,  # type: ignore[attr-defined]
        )
        self.audio_source_button.grid(row=2, column=3, sticky="ew")  # type: ignore[attr-defined]

        controls = ctk.CTkFrame(left)
        controls.pack(fill="x", padx=8, pady=(0, 8))

        controls_row = ctk.CTkFrame(controls, fg_color="transparent")
        controls_row.pack(fill="x", padx=8, pady=(6, 8))

        btn_refresh = ctk.CTkButton(
            controls_row,
            text="\u21bb",
            width=40,
            command=self.manual_refresh_songs,  # type: ignore[attr-defined]
        )
        btn_refresh.pack(side="left", padx=(0, 6))
        Tooltip(btn_refresh, "Refresh Songs")

        btn_convert = ctk.CTkButton(
            controls_row,
            text="\u21c4",
            width=40,
            command=self.convert_audio,  # type: ignore[attr-defined]
        )
        btn_convert.pack(side="left", padx=(0, 6))
        Tooltip(btn_convert, "Convert Songs")
        btn_save = ctk.CTkButton(
            controls_row,
            text="\U0001f4be",
            width=40,
            command=self.menu_save,  # type: ignore[attr-defined]
        )
        btn_save.pack(side="left", padx=(0, 6))
        Tooltip(btn_save, "Save Project")
        btn_load = ctk.CTkButton(
            controls_row,
            text="\U0001f4c1",
            width=40,
            command=self.menu_load,  # type: ignore[attr-defined]
        )
        btn_load.pack(side="left", padx=(0, 6))
        Tooltip(btn_load, "Load Project")

        btn_poster = ctk.CTkButton(
            controls_row,
            text="\u25a7",
            width=40,
            command=self.apply_poster_to_all,  # type: ignore[attr-defined]
        )
        btn_poster.pack(side="left", padx=(0, 6))
        Tooltip(btn_poster, "Apply Poster To All")

        btn_default = ctk.CTkButton(
            controls_row,
            text="\u25a3",
            width=40,
            command=self.apply_default_to_all,  # type: ignore[attr-defined]
        )
        btn_default.pack(side="left", padx=(0, 6))
        Tooltip(btn_default, "Apply Mod Default to All (Random Textures)")

        cassette_switch_wrap = ctk.CTkFrame(controls_row, fg_color="transparent")
        cassette_switch_wrap.pack(side="left", padx=(20, 8))
        if self.cassette_switch_icon is not None:  # type: ignore[attr-defined]
            ctk.CTkLabel(
                cassette_switch_wrap,
                text="",
                image=self.cassette_switch_icon,  # type: ignore[attr-defined]
            ).pack(side="left", padx=(0, 6))
        else:
            ctk.CTkLabel(cassette_switch_wrap, text="Cass").pack(
                side="left", padx=(0, 6)
            )
        self.bulk_cassette_switch = ctk.CTkSwitch(  # type: ignore[attr-defined]
            cassette_switch_wrap,
            text="",
            width=44,
            switch_width=36,
            switch_height=18,
            variable=self.bulk_cassette_var,  # type: ignore[attr-defined]
            command=lambda: self.bulk_set(  # type: ignore[attr-defined]
                "cassette",
                bool(self.bulk_cassette_var.get()),  # type: ignore[attr-defined]
            ),
        )
        self.bulk_cassette_switch.pack(side="left")  # type: ignore[attr-defined]
        Tooltip(self.bulk_cassette_switch, "Toggle All Cassettes")  # type: ignore[attr-defined]

        vinyl_switch_wrap = ctk.CTkFrame(controls_row, fg_color="transparent")
        vinyl_switch_wrap.pack(side="left", padx=(0, 22))
        if self.vinyl_switch_icon is not None:  # type: ignore[attr-defined]
            ctk.CTkLabel(vinyl_switch_wrap, text="", image=self.vinyl_switch_icon).pack(  # type: ignore[attr-defined]
                side="left", padx=(0, 6)
            )
        else:
            ctk.CTkLabel(vinyl_switch_wrap, text="Vinyl").pack(side="left", padx=(0, 6))
        self.bulk_vinyl_switch = ctk.CTkSwitch(  # type: ignore[attr-defined]
            vinyl_switch_wrap,
            text="",
            width=44,
            switch_width=36,
            switch_height=18,
            variable=self.bulk_vinyl_var,  # type: ignore[attr-defined]
            command=lambda: self.bulk_set("vinyl", bool(self.bulk_vinyl_var.get())),  # type: ignore[attr-defined]
        )
        self.bulk_vinyl_switch.pack(side="left")  # type: ignore[attr-defined]
        Tooltip(self.bulk_vinyl_switch, "Toggle All Vinyls")  # type: ignore[attr-defined]

        self.global_vinyl_mask_button = ctk.CTkButton(  # type: ignore[attr-defined]
            controls_row,
            text="\u25cf Inner",
            width=96,
            command=self.toggle_global_vinyl_mask,  # type: ignore[attr-defined]
        )
        self.global_vinyl_mask_button.pack(side="left", padx=(0, 6))  # type: ignore[attr-defined]
        Tooltip(self.global_vinyl_mask_button, "Toggle Vinyl Mask")  # type: ignore[attr-defined]

        btn_mix = ctk.CTkButton(
            controls_row,
            text="\u266b Mixtape",
            width=104,
            command=self.open_song_builder_popup,  # type: ignore[attr-defined]
        )
        btn_mix.pack(side="left", padx=(0, 6))
        Tooltip(btn_mix, "Create Mix")

        ctk.CTkButton(
            controls_row,
            text="Build",
            width=96,
            command=self.build_pack,  # type: ignore[attr-defined]
            font=ctk.CTkFont(weight="bold"),
        ).pack(side="right", padx=(6, 0))
        self._refresh_global_vinyl_mask_button()  # type: ignore[attr-defined]

        songs = ctk.CTkFrame(left)
        songs.pack(fill="both", expand=True, padx=8, pady=8)

        filter_row = ctk.CTkFrame(songs, fg_color="transparent")
        filter_row.pack(fill="x", padx=8, pady=(8, 0))
        self.filter_entry = ctk.CTkEntry(  # type: ignore[attr-defined]
            filter_row,
            textvariable=self.filter_var,
            placeholder_text="Filter songs...",  # type: ignore[attr-defined]
        )
        self.filter_entry.pack(fill="x", expand=True)  # type: ignore[attr-defined]
        self.filter_entry.bind("<KeyRelease>", self.on_filter_change)  # type: ignore[attr-defined]

        table_wrap = ctk.CTkFrame(songs, fg_color="transparent")
        table_wrap.pack(fill="both", expand=True)

        cols = ("source", "preview", "status", "cassette", "vinyl", "bside", "cover")
        self.tree = ttk.Treeview(  # type: ignore[attr-defined]
            table_wrap, columns=cols, show="headings", height=14, selectmode="extended"
        )

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Treeview",
            rowheight=24,
            font=("Segoe UI Emoji", 11),
            background="#262b33",
            fieldbackground="#262b33",
            foreground="#e6ebf2",
        )
        style.map(
            "Treeview",
            background=[("selected", "#355d8c")],
            foreground=[("selected", "#f5f8ff")],
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 10, "bold"),
            background="#313844",
            foreground="#d8dee8",
            relief="flat",
            borderwidth=0,
        )
        style.map(
            "Treeview.Heading",
            background=[("active", "#3a4250")],
            foreground=[("active", "#c7ceda")],
        )

        for col, text, w in (
            ("source", "Song", 330),
            ("preview", "", 40),
            ("status", "Status", 120),
            ("cassette", "Cass", 60),
            ("vinyl", "Vinyl", 60),
            ("bside", "B-Side", 140),
            ("cover", "Item Image", 180),
        ):
            self.tree.heading(  # type: ignore[attr-defined]
                col,
                text=text,
                command=lambda c=col: self.sort_by_column(c),  # type: ignore[attr-defined]
            )
            self.tree.column(col, width=w, anchor="w")  # type: ignore[attr-defined]

        self.tree.tag_configure("odd", background="#2b3038", foreground="#e6ebf2")  # type: ignore[attr-defined]
        self.tree.tag_configure("even", background="#252a32", foreground="#e6ebf2")  # type: ignore[attr-defined]
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)  # type: ignore[attr-defined]
        self.tree.bind("<Button-1>", self.on_tree_click)  # type: ignore[attr-defined]
        self.tree.bind("<Double-1>", self.on_tree_double_click)  # type: ignore[attr-defined]
        self.tree.bind("<Button-3>", self.on_tree_right_click)  # type: ignore[attr-defined]
        self.tree.bind("<Delete>", self.on_delete_key)  # type: ignore[attr-defined]
        self.tree.bind("<Control-KeyPress>", self._on_tree_ctrl_key, add="+")  # type: ignore[attr-defined]
        self.tree.bind("<ButtonRelease-1>", self.on_tree_release)  # type: ignore[attr-defined]
        self.tree.bind("<Motion>", self.on_tree_motion)  # type: ignore[attr-defined]
        self.tree.bind("<Leave>", self.on_tree_leave)  # type: ignore[attr-defined]

        yscroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)  # type: ignore[attr-defined]
        self.tree.configure(yscrollcommand=yscroll.set)  # type: ignore[attr-defined]
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=(8, 8))  # type: ignore[attr-defined]
        yscroll.pack(side="right", fill="y", pady=(8, 8), padx=(0, 8))

        song_actions = ctk.CTkFrame(songs, fg_color="transparent")
        song_actions.configure(height=40)
        song_actions.pack_propagate(False)
        song_actions.pack(fill="x", padx=8, pady=(0, 4))
        self.add_song_button = ctk.CTkButton(  # type: ignore[attr-defined]
            song_actions,
            text="+",
            width=34,
            height=34,
            command=self.add_song_files,  # type: ignore[attr-defined]
        )
        self.add_song_button.pack(side="left")  # type: ignore[attr-defined]
        Tooltip(self.add_song_button, "Add Song(s)")  # type: ignore[attr-defined]
        self.remove_song_button = ctk.CTkButton(  # type: ignore[attr-defined]
            song_actions,
            text="-",
            width=34,
            height=34,
            command=self.remove_selected_songs,  # type: ignore[attr-defined]
        )
        self.remove_song_button.pack(side="left", padx=(6, 0))  # type: ignore[attr-defined]
        Tooltip(self.remove_song_button, "Remove Song")  # type: ignore[attr-defined]
        self.move_song_up_button = ctk.CTkButton(  # type: ignore[attr-defined]
            song_actions,
            text="\u2191",
            width=34,
            height=34,
            command=self.move_selected_songs_up,  # type: ignore[attr-defined]
        )
        self.move_song_up_button.pack(side="left", padx=(6, 0))  # type: ignore[attr-defined]
        Tooltip(self.move_song_up_button, "Move Up")  # type: ignore[attr-defined]
        self.move_song_down_button = ctk.CTkButton(  # type: ignore[attr-defined]
            song_actions,
            text="\u2193",
            width=34,
            height=34,
            command=self.move_selected_songs_down,  # type: ignore[attr-defined]
        )
        self.move_song_down_button.pack(side="left", padx=(6, 0))  # type: ignore[attr-defined]
        Tooltip(self.move_song_down_button, "Move Down")  # type: ignore[attr-defined]

        self.preview_title_label = ctk.CTkLabel(  # type: ignore[attr-defined]
            right, text="Build Preview", font=ctk.CTkFont(size=16, weight="bold")
        )
        self.preview_title_label.pack(anchor="w", padx=10, pady=(10, 4))  # type: ignore[attr-defined]
        self.progress_bar = ctk.CTkProgressBar(right, variable=self.build_progress_var)  # type: ignore[attr-defined]
        self.progress_bar.pack(fill="x", padx=10, pady=(0, 4))  # type: ignore[attr-defined]
        self.progress_bar.set(0)  # type: ignore[attr-defined]
        self.preview_scroll = ctk.CTkScrollableFrame(right)  # type: ignore[attr-defined]
        self.preview_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 8))  # type: ignore[attr-defined]

        ctk.CTkLabel(right, textvariable=self.status_var, anchor="w").pack(  # type: ignore[attr-defined]
            fill="x", padx=10, pady=(0, 8)
        )
        complete = ctk.CTkFrame(right)
        complete.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkLabel(complete, text="Completion").pack(anchor="w", padx=8, pady=(8, 2))
        complete_buttons = ctk.CTkFrame(complete, fg_color="transparent")
        complete_buttons.pack(padx=8, pady=(4, 10), fill="x")
        ctk.CTkButton(
            complete_buttons,
            text="Open Output Folder",
            command=self.open_output_folder,  # type: ignore[attr-defined]
        ).pack(fill="x", pady=(0, 6))
        ctk.CTkButton(
            complete_buttons,
            text="Copy to Workshop",
            command=self.copy_to_workshop,  # type: ignore[attr-defined]
        ).pack(fill="x", pady=(0, 6))
        ctk.CTkButton(complete_buttons, text="Clear", command=self.clear_preview).pack(  # type: ignore[attr-defined]
            fill="x"
        )

    def _build_menu_bar(self: "SimpleMoozicBuilderUI") -> None:  # type: ignore[misc]
        self.menu_bar = tk.Menu(self)  # type: ignore[attr-defined]
        self.file_menu = tk.Menu(self.menu_bar, tearoff=0)  # type: ignore[attr-defined]
        self.file_menu.add_command(label="New", command=self.clear_preview)  # type: ignore[attr-defined]
        self.file_menu.add_separator()  # type: ignore[attr-defined]
        self.file_menu.add_command(  # type: ignore[attr-defined]
            label="Save",
            accelerator="Ctrl+S",
            command=self.menu_save,  # type: ignore[attr-defined]
        )
        self.file_menu.add_command(  # type: ignore[attr-defined]
            label="Load",
            accelerator="Ctrl+O",
            command=self.menu_load,  # type: ignore[attr-defined]
        )
        self.file_menu.add_command(label="Save As", command=self.menu_save_as)  # type: ignore[attr-defined]
        self.recent_menu = tk.Menu(self.file_menu, tearoff=0)  # type: ignore[attr-defined]
        self.file_menu.add_cascade(label="Recent", menu=self.recent_menu)  # type: ignore[attr-defined]
        self.file_menu.add_separator()  # type: ignore[attr-defined]
        self.file_menu.add_command(label="Exit", command=self.on_close)  # type: ignore[attr-defined]
        self._refresh_recent_menu()  # type: ignore[attr-defined]
        self.menu_bar.add_cascade(label="File", menu=self.file_menu)  # type: ignore[attr-defined]
        self.menu_bar.add_command(  # type: ignore[attr-defined]
            label="Create Mix",
            command=self.open_song_builder_popup,  # type: ignore[attr-defined]
        )
        self.configure(menu=self.menu_bar)  # type: ignore[attr-defined]
