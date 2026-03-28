"""Unit tests for simple_moozic_builder.core.sanitize."""

from __future__ import annotations

import pytest
from simple_moozic_builder.core.sanitize import (
    safe_song_stem,
    sanitize_id,
    unique_sanitize_id,
    display_name_from_file,
    _pz_safe_display_text,
    _safe_audio_output_name,
)
from pathlib import Path


class TestSafeSongStem:
    def test_normal_name(self) -> None:
        assert safe_song_stem("My Song") == "My Song"

    def test_empty_string(self) -> None:
        assert safe_song_stem("") == "New Song"

    def test_whitespace_only(self) -> None:
        assert safe_song_stem("   ") == "New Song"

    def test_strips_illegal_chars(self) -> None:
        result = safe_song_stem("Song: <remix>/version")
        # Colon, angle brackets and slash are stripped
        assert "<" not in result
        assert ">" not in result
        assert "/" not in result
        assert ":" not in result

    def test_trailing_dots_stripped(self) -> None:
        assert safe_song_stem("Song...").rstrip(".") == safe_song_stem("Song...")
        assert not safe_song_stem("Song...").endswith(".")

    def test_strips_backslash(self) -> None:
        assert "\\" not in safe_song_stem("Song\\Name")

    def test_strips_pipe(self) -> None:
        assert "|" not in safe_song_stem("Song|Name")

    def test_strips_question_mark(self) -> None:
        assert "?" not in safe_song_stem("Song?")

    def test_strips_asterisk(self) -> None:
        assert "*" not in safe_song_stem("Song*")

    def test_non_empty_result_for_only_illegal_chars(self) -> None:
        result = safe_song_stem("<<>>")
        assert result == "New Song"


class TestSanitizeId:
    def test_normal_ascii(self) -> None:
        assert sanitize_id("MySong") == "MySong"

    def test_strips_extension(self) -> None:
        assert sanitize_id("my_song.ogg") == "mysong"

    def test_unicode_stripped(self) -> None:
        result = sanitize_id("Ünïcödé Sóng")
        assert result.isascii()
        assert result.isalnum()

    def test_empty_string_falls_back(self) -> None:
        assert sanitize_id("") == "Track"

    def test_truncates_to_48(self) -> None:
        long_name = "A" * 60
        result = sanitize_id(long_name)
        assert len(result) <= 48

    def test_digits_only_still_alphanumeric(self) -> None:
        result = sanitize_id("1234")
        assert result == "1234"

    def test_underscores_stripped(self) -> None:
        # sanitize_id removes non-alphanumeric; underscores are stripped
        result = sanitize_id("my_song")
        assert "_" not in result


class TestUniqueSanitizeId:
    def test_no_collision(self) -> None:
        used: set[str] = set()
        result = unique_sanitize_id("Song", used)
        assert result == "Song"
        assert "Song" in used

    def test_collision_appends_suffix(self) -> None:
        used: set[str] = {"Song"}
        result = unique_sanitize_id("Song", used)
        assert result != "Song"
        assert result in used

    def test_multiple_collisions(self) -> None:
        used: set[str] = set()
        r1 = unique_sanitize_id("Song", used)
        r2 = unique_sanitize_id("Song", used)
        r3 = unique_sanitize_id("Song", used)
        assert r1 != r2
        assert r2 != r3

    def test_empty_input_gets_suffix(self) -> None:
        used: set[str] = set()
        result = unique_sanitize_id("", used)
        assert result  # non-empty
        assert result in used

    def test_updates_used_set(self) -> None:
        used: set[str] = set()
        r = unique_sanitize_id("Alpha", used)
        assert r in used


class TestDisplayNameFromFile:
    def test_underscores_to_spaces(self) -> None:
        path = Path("my_cool_song.ogg")
        assert display_name_from_file(path) == "my cool song"

    def test_strips_extension(self) -> None:
        path = Path("track.ogg")
        assert display_name_from_file(path) == "track"

    def test_no_underscores(self) -> None:
        path = Path("SomeSong.ogg")
        assert display_name_from_file(path) == "SomeSong"


class TestPzSafeDisplayText:
    def test_strips_double_quotes(self) -> None:
        assert '"' not in _pz_safe_display_text('Say "hello"')

    def test_strips_backslash(self) -> None:
        assert "\\" not in _pz_safe_display_text("path\\to\\thing")

    def test_strips_pipe(self) -> None:
        assert "|" not in _pz_safe_display_text("a|b")

    def test_normal_text_unchanged(self) -> None:
        assert _pz_safe_display_text("Normal Text") == "Normal Text"

    def test_comma_preserved(self) -> None:
        result = _pz_safe_display_text("Song, with comma")
        assert "," in result


class TestSafeAudioOutputName:
    def test_normal_key(self) -> None:
        assert _safe_audio_output_name("MySong") == "MySong.ogg"

    def test_b_side(self) -> None:
        assert _safe_audio_output_name("MySong", side_b=True) == "MySong_B.ogg"

    def test_illegal_chars_replaced(self) -> None:
        result = _safe_audio_output_name("My Song")
        assert " " not in result
        assert result.endswith(".ogg")
