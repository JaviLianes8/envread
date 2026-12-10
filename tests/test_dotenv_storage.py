"""Assignments are checked before any part of the batch is installed."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from envread import DotenvError, load_dotenv, parse_dotenv


@pytest.mark.parametrize("line", ["BROKEN=left\0right", "BAD\0NAME=demo"])
def test_nul_refused_before_any_assignment(tmp_path: Path, line: str) -> None:
    path = tmp_path / "settings.txt"
    path.write_text(f"FIRST=before\n{line}\n", encoding="utf-8")
    isolated: dict[str, str] = {}
    with patch.object(os, "environ", isolated), pytest.raises(DotenvError) as error:
        load_dotenv(path)
    assert error.value.line == 2
    assert error.value.path == str(path)
    assert "left" not in str(error.value)
    assert isolated == {}


@pytest.mark.skipif(os.name != "nt", reason="Windows counts UTF-16 code units")
def test_supplementary_characters_take_two_units(tmp_path: Path) -> None:
    path = tmp_path / "settings.txt"
    pair = chr(0x1F331)
    isolated: dict[str, str] = {}
    with patch.object(os, "environ", isolated):
        path.write_text("K=" + pair * 16382 + "a", encoding="utf-8")
        assert load_dotenv(path) == {"K": pair * 16382 + "a"}
        path.write_text("FIRST=x\nK=" + pair * 16383, encoding="utf-8")
        with pytest.raises(DotenvError) as error:
            load_dotenv(path, override=True)
        assert error.value.line == 2
        assert isolated == {"K": pair * 16382 + "a"}


def test_expanded_size_limit_counts_the_resolved_value() -> None:
    source = {"X": "v" * 524288}
    assert len(parse_dotenv("A=${X}${X}", source)["A"]) == 1048576
    with pytest.raises(DotenvError, match="1048576") as error:
        parse_dotenv("A=${X}${X}v", source)
    assert error.value.line == 1


def test_assignment_budget_counts_each_occurrence() -> None:
    source = {"X": "v" * 1048575}
    assert len(parse_dotenv("A=${X}\n" * 8, source)["A"]) == 1048575
    with pytest.raises(DotenvError, match="8388608") as error:
        parse_dotenv("A=${X}\n" * 8 + "B=z", source)
    assert error.value.line == 9
