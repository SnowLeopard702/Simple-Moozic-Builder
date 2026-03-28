"""Project Zomboid Steam Workshop text file generation.

Public API:
    write_workshop(root, name, songs) -> None
    write_workshop_txt_extended(root, name, oggs, song_b_sides, song_display_names, song_mode_labels) -> None
    _workshop_mix_table_lines(tracks) -> list[str]
    _workshop_mode_label(include_cassette, include_vinyl, is_mixtape) -> str
    workshop_song_lines(oggs, song_b_sides, song_display_names, song_mode_labels) -> list[str]
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from ..core.paths import write
from ..core.sanitize import display_name_from_file
from ..audio.mix import _read_mix_metadata


def _workshop_mix_table_lines(tracks: list[str]) -> list[str]:
    """Return BBCode table lines listing numbered tracks."""
    out = ["[table]", "[tr][th]#[/th][th]Track[/th][/tr]"]
    for idx, track in enumerate(tracks, start=1):
        out.append(f"[tr][td]{idx}[/td][td]{track}[/td][/tr]")
    out.append("[/table]")
    return out


def _workshop_mode_label(
    include_cassette: bool,
    include_vinyl: bool,
    is_mixtape: bool,
) -> str:
    """Return a BBCode mode label string (e.g. '[i]Mixtape Cassette & Vinyl[/i]')."""
    if include_cassette and include_vinyl:
        base = "Cassette & Vinyl"
    elif include_cassette:
        base = "Cassette"
    elif include_vinyl:
        base = "Vinyl"
    else:
        return ""
    if is_mixtape:
        base = f"Mixtape {base}"
    return f"[i]{base}[/i]"


def workshop_song_lines(
    oggs: list[Path],
    song_b_sides: Optional[dict[str, "Path | str"]] = None,
    song_display_names: Optional[dict[str, str]] = None,
    song_mode_labels: Optional[dict[str, str]] = None,
) -> list[str]:
    """Return BBCode description lines for each OGG, including mixtape track tables when present."""
    out: list[str] = []
    b_map = song_b_sides or {}
    d_map = song_display_names or {}
    m_map = song_mode_labels or {}
    for ogg in oggs:
        a_side = str(d_map.get(ogg.name) or display_name_from_file(ogg))
        a_mix_tracks = _read_mix_metadata(ogg)
        mode_label = str(m_map.get(ogg.name) or "").strip()

        b_side_name = ""
        b_mix_tracks: list[str] = []
        b_raw = b_map.get(ogg.name)
        if b_raw:
            try:
                b_path = Path(b_raw)
                if b_path.exists() and b_path.is_file():
                    b_side_name = display_name_from_file(b_path)
                    if b_path.suffix.lower() == ".ogg":
                        b_mix_tracks = _read_mix_metadata(b_path)
            except Exception:
                b_side_name = ""
                b_mix_tracks = []

        if not a_mix_tracks and not b_mix_tracks:
            title_line = f"[b]{a_side}[/b]"
            if mode_label:
                title_line += f" {mode_label}"
            out.append(title_line)
            if b_side_name:
                out.append(f"[i]B-Side: {b_side_name}[/i]")
            continue

        # Structured rendering when either side is a mixtape.
        title_suffix: list[str] = []
        if mode_label:
            title_suffix.append(mode_label)
        out.append(
            f"[b]{a_side}[/b]" + (f" {' '.join(title_suffix)}" if title_suffix else "")
        )
        if a_mix_tracks:
            out.append(f"[i]A-Side: {a_side}[/i]")
            out.extend(_workshop_mix_table_lines(a_mix_tracks))
        if b_side_name:
            if b_mix_tracks:
                out.append(f"[i]B-Side: {b_side_name}[/i]")
                out.extend(_workshop_mix_table_lines(b_mix_tracks))
            else:
                out.append(f"[i]B-Side: {b_side_name}[/i]")
    return out


def write_workshop(root: Path, name: str, songs: Optional[list[str]] = None) -> None:
    """Write the Steam Workshop workshop.txt file into root."""
    lines = [
        "version=1",
        "id=",
        f"title={name}",
        "description=[i] Generated with Simple Moozic Builder [/i]",
        f"description=[h2]{name}[/h2]",
    ]
    if songs:
        lines.append("description=[h3]Song List[/h3]")
        for song in songs:
            song_name = (song or "").strip()
            if song_name:
                lines.append(f"description={song_name}")
    lines.extend(
        [
            "tags=Build 42;Multiplayer;Music;Simple Moozic Builder",
            "visibility=unlisted",
            "",
        ]
    )
    content = "\n".join(lines)
    write(root / "workshop.txt", content)
