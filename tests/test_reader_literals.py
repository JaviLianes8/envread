"""Literal reader behavior when configured values could look ambiguous."""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from envread import Env


def test_enum_name_takes_precedence_over_another_members_value() -> None:
    class Color(Enum):
        FIRST = "BLUE"
        BLUE = "second"

    assert Env({"COLOR": "BLUE"}).enum("COLOR", Color) is Color.BLUE


def test_path_preserves_surrounding_spaces() -> None:
    result = Env({"FILE": " padded "}).path("FILE")
    assert result == Path(" padded ")
    assert result.name == " padded "


def test_empty_is_unset_keeps_a_whitespace_only_raw_value() -> None:
    reader = Env({"NOTE": " ", "EMPTY": ""}, empty_is_unset=True)
    assert reader.raw("NOTE") == " "
    assert reader.raw("EMPTY") is None
