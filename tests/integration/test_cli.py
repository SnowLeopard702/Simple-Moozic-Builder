"""CLI smoke tests for simple_moozic_builder.cli."""

from __future__ import annotations

import subprocess
import sys

import pytest


def test_help_exits_zero() -> None:
    """python -m simple_moozic_builder --help should exit 0 and show help."""
    result = subprocess.run(
        [sys.executable, "-m", "simple_moozic_builder", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "usage" in result.stdout.lower() or "usage" in result.stderr.lower()


def test_cassette_help_exits_zero() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "simple_moozic_builder", "cassette", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0


def test_vinyl_help_exits_zero() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "simple_moozic_builder", "vinyl", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0


def test_parse_args_cassette() -> None:
    """parse_args() with sys.argv set should return a Namespace with mode='cassette'."""
    import sys
    from unittest.mock import patch

    with patch("sys.argv", ["smb", "cassette", "--mod-id", "TestMod"]):
        from simple_moozic_builder.cli.main import parse_args

        ns = parse_args()
    assert ns.mode == "cassette"
    assert ns.mod_id == "TestMod"


def test_parse_args_vinyl() -> None:
    import sys
    from unittest.mock import patch

    with patch("sys.argv", ["smb", "vinyl", "--mod-id", "VinylMod"]):
        from simple_moozic_builder.cli.main import parse_args

        ns = parse_args()
    assert ns.mode == "vinyl"
    assert ns.mod_id == "VinylMod"


def test_parse_args_custom_cassettes_boolean() -> None:
    from unittest.mock import patch

    with patch(
        "sys.argv", ["smb", "cassette", "--mod-id", "X", "--custom-cassettes", "y"]
    ):
        from simple_moozic_builder.cli.main import parse_args

        ns = parse_args()
    assert ns.custom_cassettes is True


def test_parse_args_vinyl_art_placement() -> None:
    from unittest.mock import patch

    with patch(
        "sys.argv",
        ["smb", "vinyl", "--mod-id", "X", "--vinyl-art-placement", "outside"],
    ):
        from simple_moozic_builder.cli.main import parse_args

        ns = parse_args()
    assert ns.vinyl_art_placement == "outside"
