"""A short-lived output consumer must not leave a second error at Python exit."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from procs import child_env, run_cli


@pytest.mark.parametrize("args", [("get", "COUNT"), ("--help",), ("--version",)])
@pytest.mark.parametrize("mode", [[], ["-u"]])
def test_closed_output_is_quiet(args: tuple[str, ...], mode: list[str]) -> None:
    reader, writer = os.pipe()
    os.close(reader)
    with os.fdopen(writer, "wb", buffering=0) as sink:
        child = subprocess.run(
            [sys.executable, *mode, "-m", "envread", *args],
            stdout=sink,
            stderr=subprocess.PIPE,
            env=child_env({"COUNT": "15"}),
            timeout=30,
        )
    assert child.returncode == 1
    assert child.stderr == b""


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="requires an always-full device")
@pytest.mark.parametrize("args", [("get", "COUNT"), ("--help",), ("--version",)])
def test_full_output_reports_one_error(args: tuple[str, ...]) -> None:
    with Path("/dev/full").open("wb", buffering=0) as sink:
        child = subprocess.run(
            [sys.executable, "-m", "envread", *args],
            stdout=sink,
            stderr=subprocess.PIPE,
            env=child_env({"COUNT": "15"}),
            timeout=30,
        )
    assert child.returncode == 1 and len(child.stderr.splitlines()) == 1
    assert b"envread:" in child.stderr


@pytest.mark.parametrize(
    "args",
    [
        ("get", "COUNT", "--synthetic-marker"),
        ("get", "COUNT", "--type", "synthetic-marker"),
        ("check", "not-a-path", "--format", "synthetic-marker"),
    ],
)
def test_invalid_arguments_do_not_echo_the_value(args: tuple[str, ...]) -> None:
    child = run_cli({}, *args)
    assert child.returncode == 1
    assert "synthetic-marker" not in child.stderr
