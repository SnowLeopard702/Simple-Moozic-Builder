"""Shared pytest fixtures for Simple Moozic Builder tests."""

from __future__ import annotations

import struct
import wave
from pathlib import Path

import pytest
from PIL import Image


@pytest.fixture
def tmp_audio_dir(tmp_path: Path) -> Path:
    """Create a temporary audio workspace with source/ and cache/ subdirs."""
    (tmp_path / "source").mkdir()
    (tmp_path / "cache").mkdir()
    return tmp_path


@pytest.fixture
def sample_ogg(tmp_path: Path) -> Path:
    """Create a minimal silent mono OGG file using soundfile (via the venv)."""
    try:
        import soundfile as sf  # type: ignore
        import numpy as np  # type: ignore
    except ImportError:
        pytest.skip("soundfile / numpy not available")
    ogg_path = tmp_path / "test_song.ogg"
    silence = np.zeros(44100, dtype="float32")  # 1 second at 44100 Hz
    sf.write(str(ogg_path), silence, 44100, format="ogg", subtype="vorbis")
    return ogg_path


@pytest.fixture
def sample_cover(tmp_path: Path) -> Path:
    """Create a 256x256 solid red PNG."""
    img = Image.new("RGB", (256, 256), color=(200, 50, 50))
    path = tmp_path / "cover.png"
    img.save(str(path))
    return path


@pytest.fixture
def sample_template(tmp_path: Path) -> Path:
    """Create a minimal 256x256 template PNG with a magenta key region."""
    img = Image.new("RGBA", (256, 256), color=(128, 128, 128, 255))
    # Paint a 64x64 magenta region at (96, 96) as the key area
    for x in range(96, 160):
        for y in range(96, 160):
            img.putpixel((x, y), (255, 0, 255, 255))
    path = tmp_path / "template.png"
    img.save(str(path))
    return path


@pytest.fixture
def minimal_assets(tmp_path: Path, sample_cover: Path) -> Path:
    """Create a minimal assets directory stub."""
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "poster").mkdir()
    return assets
