from pathlib import Path

import pytest

from avbmr.cli import VIDEO_EXTENSIONS, make_output_path


def test_default_suffix_is_inserted_before_extension():
    assert make_output_path(Path("input.mp4")) == Path("input.speech.mp4")


def test_custom_name_uses_input_extension():
    assert make_output_path(Path("input.mkv"), "final") == Path("final.mkv")


def test_custom_name_with_extension_does_not_duplicate_extension():
    assert make_output_path(Path("input.mp4"), "final.mp4") == Path("final.mp4")


def test_empty_name_is_rejected():
    with pytest.raises(ValueError):
        make_output_path(Path("input.mp4"), "  ")


def test_path_in_name_is_rejected():
    with pytest.raises(ValueError):
        make_output_path(Path("input.mp4"), "../final")


@pytest.mark.parametrize("suffix", [".mp4", ".mkv", ".mov", ".m4v", ".avi", ".webm"])
def test_supported_video_extensions(suffix):
    assert suffix in VIDEO_EXTENSIONS
