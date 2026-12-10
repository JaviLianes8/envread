"""Diagnostics stay short without changing structured errors or results."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from procs import run_cli

from envread import Env, InvalidEnvError, MissingEnvError


def test_missing_name_is_short_in_text_but_intact_in_the_error() -> None:
    name = "LONG_" + "X" * 250 + "_TAIL"
    with pytest.raises(MissingEnvError) as caught:
        Env({}).str(name)
    assert caught.value.name == name
    assert len(str(caught.value)) < 220
    assert "LONG_XXXXXXXX" in str(caught.value) and "_TAIL" not in str(caught.value)


@pytest.mark.parametrize("secret", [False, True])
def test_invalid_name_is_short_in_text_but_intact_in_the_error(secret: bool) -> None:
    name = "LONG_" + "X" * 250 + "_TAIL"
    with pytest.raises(InvalidEnvError) as caught:
        Env({name: "sample-value"}).int(name, secret=secret)
    assert caught.value.name == name
    assert caught.value.value == ("***" if secret else "sample-value")
    assert len(str(caught.value)) < 220
    assert "LONG_XXXXXXXX" in str(caught.value) and "_TAIL" not in str(caught.value)
    assert ("sample-value" in str(caught.value)) is not secret


def test_unknown_spec_flag_is_not_echoed(tmp_path: Path) -> None:
    spec = tmp_path / "test.spec"
    token = "SYNTHETIC_" + "X" * 1450
    spec.write_text(f"DEMO int {token}\n", encoding="utf-8")
    run = run_cli({}, "check", str(spec))
    assert run.returncode == 1 and run.stdout == ""
    assert len(run.stderr) < 220
    assert f"{spec}:1:" in run.stderr
    assert "unknown flag" in run.stderr and "SYNTHETIC_" not in run.stderr


def test_long_name_does_not_pad_other_text_rows(tmp_path: Path) -> None:
    name = "LONG_" + "X" * 1400
    spec = tmp_path / "test.spec"
    spec.write_text(f"{name} int\nDEMO int\nCOUNT int\n", encoding="utf-8")
    shown = run_cli({}, "check", str(spec))
    assert shown.returncode == 1
    long_row, first_short_row, second_short_row = shown.stdout.splitlines()
    assert name in long_row
    assert len(first_short_row) <= 120 and len(second_short_row) <= 120
    assert first_short_row.endswith("int: not set")
    assert second_short_row.endswith("int: not set")
    structured = run_cli({}, "check", str(spec), "--format", "json")
    assert structured.returncode == 1
    rows = json.loads(structured.stdout)["variables"]
    assert [row["name"] for row in rows] == [name, "DEMO", "COUNT"]
    assert len(rows[0]["error"]) < 220
