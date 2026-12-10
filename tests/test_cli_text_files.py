"""Malformed configuration files should not produce a Python traceback."""

from __future__ import annotations

from pathlib import Path

import pytest
from procs import run_cli

from envread import DotenvError, read_dotenv


@pytest.mark.parametrize("line_break", [b"\n", b"\r\n", b"\r"])
def test_non_utf8_dotenv_names_the_line(tmp_path: Path, line_break: bytes) -> None:
    path = tmp_path / "settings.txt"
    path.write_bytes(b"FIRST=ok" + line_break + b"SECOND=\xff")
    with pytest.raises(DotenvError) as error:
        read_dotenv(path, environ={})
    assert error.value.line == 2 and error.value.path == str(path)
    assert "UTF-8" in str(error.value)
    assert "SECOND" not in str(error.value)


@pytest.mark.parametrize("target", ["spec", "dotenv"])
def test_bad_utf8_cli_is_a_single_line(tmp_path: Path, target: str) -> None:
    path = tmp_path / "settings.txt"
    path.write_bytes(b"# comment\nPORT \xff")
    args = ("check", str(path)) if target == "spec" else ("get", "PORT", "--env-file", str(path))
    run = run_cli({}, *args)
    assert run.returncode == 1 and not run.stdout
    assert len(run.stderr.splitlines()) == 1
    assert f"{path}:2:" in run.stderr and "UTF-8" in run.stderr
