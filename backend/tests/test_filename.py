"""Tests for safe filename sanitization per specification 5.9."""

from app.utils.filename import sanitize_filename


def test_sanitize_basic():
    assert sanitize_filename("Simple Title") == "Simple Title"


def test_sanitize_illegal_characters():
    # My Video: Episode 1?.mp4 -> My Video Episode 1.mp4
    assert sanitize_filename("My Video: Episode 1?") == "My Video Episode 1"
    assert sanitize_filename('test<file>*name?"foo"|bar/baz\\qux') == "test file name foo bar baz qux"


def test_sanitize_reserved_windows_names():
    assert sanitize_filename("CON") == "_CON"
    assert sanitize_filename("prn.txt") == "_prn.txt"
    assert sanitize_filename("nul") == "_nul"
    assert sanitize_filename("com1") == "_com1"


def test_sanitize_dots_and_whitespace():
    assert sanitize_filename("   hello   ") == "hello"
    assert sanitize_filename("hello....") == "hello"
    assert sanitize_filename("..trailing..") == "trailing"
    assert sanitize_filename("   ") == "video"
    assert sanitize_filename("") == "video"


def test_sanitize_length_limit():
    long_name = "a" * 300
    res = sanitize_filename(long_name, max_len=150)
    assert len(res) == 150

