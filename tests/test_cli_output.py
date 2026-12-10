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


@pytest.mark.parametrize("kind", ["absent", "closed"])
@pytest.mark.parametrize("args", [("get", "COUNT"), ("--help",), ("--version",)])
def test_unavailable_stdout_reports_only_the_failure(
    kind: str, args: tuple[str, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    from io import StringIO

    from envread._cli import main

    rejected = StringIO()
    rejected.close()
    diagnostics = StringIO()
    monkeypatch.setattr(sys, "stderr", diagnostics)
    monkeypatch.setattr(sys, "stdout", None if kind == "absent" else rejected)
    monkeypatch.setenv("COUNT", "15")
    assert main(args) == 1
    assert diagnostics.getvalue() == "envread: output failed: standard output is unavailable\n"
    assert not diagnostics.closed
    assert rejected.closed


@pytest.mark.parametrize("kind", ["absent", "closed"])
def test_unavailable_stderr_has_no_stdout_fallback(
    kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from io import StringIO

    from envread._cli import main

    rejected = StringIO()
    rejected.close()
    output = StringIO()
    monkeypatch.setattr(sys, "stdout", output)
    monkeypatch.setattr(sys, "stderr", None if kind == "absent" else rejected)
    assert main(["--not-a-command"]) == 1
    assert output.getvalue() == ""
    assert not output.closed
    assert rejected.closed


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX can start Python with fd 1 absent")
@pytest.mark.parametrize("args", [("get", "COUNT"), ("--help",), ("--version",)])
@pytest.mark.parametrize("mode", [[], ["-u"]])
def test_child_with_stdout_descriptor_closed(args: tuple[str, ...], mode: list[str]) -> None:
    child = subprocess.run(
        [
            "/bin/sh",
            "-c",
            'exec 1>&-; exec "$@"',
            "envread",
            sys.executable,
            *mode,
            "-m",
            "envread",
            *args,
        ],
        env=child_env({"COUNT": "15"}),
        stderr=subprocess.PIPE,
        timeout=30,
    )
    assert child.returncode == 1
    assert child.stderr == b"envread: output failed: standard output is unavailable\n"
