"""Parameter text in diagnostics is bounded without changing returned data."""

from __future__ import annotations

import errno
import subprocess
import sys
from dataclasses import make_dataclass
from io import StringIO
from pathlib import Path
from types import GenericAlias

import pytest
from procs import child_env, run_cli

from envread import DotenvError, Env, InvalidEnvError, load


def test_bad_check_target_is_abbreviated() -> None:
    target = "SYNTHETIC_TARGET_" + "X" * 1400 + "_TAIL"
    run = run_cli({}, "check", target)
    assert run.returncode == 1 and not run.stdout
    assert len(run.stderr) < 280
    assert "SYNTHETIC_TARGET_" in run.stderr and "_TAIL" not in run.stderr


def test_long_choice_only_gets_abbreviated_on_error() -> None:
    choice = "SYNTHETIC_CHOICE_" + "X" * 1400 + "_TAIL"
    error = run_cli({}, "get", "DEMO", "--type", f"choice:{choice}", "--default", "other")
    assert error.returncode == 1 and not error.stdout
    assert len(error.stderr) < 280
    assert "SYNTHETIC_CHOICE_" in error.stderr and "_TAIL" not in error.stderr
    success = run_cli({}, "get", "DEMO", "--type", f"choice:{choice}", "--default", choice)
    assert success.returncode == 0 and success.stdout == choice + "\n"


def test_invalid_error_bounds_presentation_without_altering_attributes() -> None:
    kind = "TYPE_" + "X" * 400 + "_TAIL"
    reason = "REASON_\n" + "X" * 400 + "_TAIL"
    error = InvalidEnvError("DEMO", "value", kind, reason)
    assert error.type_name == kind and error.reason == reason
    assert "TYPE_" in error.detail and "REASON_" in error.detail
    assert "\n" not in str(error) and "_TAIL" not in str(error)
    assert len(str(error)) < 350
    assert "REASON_" not in str(error.masked())


def test_dotenv_error_keeps_full_path_and_reason_outside_presentation() -> None:
    path = "PATH_" + "X" * 400 + "_TAIL"
    reason = "REASON_\r" + "X" * 400 + "_TAIL"
    error = DotenvError(reason, 23, path)
    assert error.reason == reason and error.path == path and error.line == 23
    rendered = str(error)
    assert len(rendered) < 430
    assert "PATH_" in rendered and ":23: REASON_" in rendered
    assert "_TAIL" not in rendered and "\r" not in rendered


def test_cli_handles_an_output_encoding_failure_without_echoing_result(tmp_path: Path) -> None:
    run = subprocess.run(
        [sys.executable, "-m", "envread", "get", "DEMO", "--default", "sample_" + chr(0xE9)],
        env=child_env({"PYTHONIOENCODING": "ascii"}),
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="ascii",
        timeout=30,
    )
    assert run.returncode == 1 and not run.stdout
    assert run.stderr == "envread: output failed: cannot encode text for the output stream\n"


def test_secret_choice_error_does_not_repeat_input_derived_labels() -> None:
    result = run_cli(
        {},
        "get",
        "DEMO",
        "--type",
        "choice:synthetic-choice",
        "--default",
        "synthetic",
        "--secret",
    )
    assert result.returncode == 1
    assert "***" in result.stderr and "synthetic" not in result.stderr


def test_unsupported_dataclass_annotation_gets_an_abbreviated_diagnostic() -> None:
    annotation = GenericAlias(tuple, (int,) * 180)
    settings = make_dataclass("Settings", [("pair", annotation)])
    with pytest.raises(TypeError) as caught:
        load(settings, Env({}))
    assert "tuple[int, int" in str(caught.value)
    assert len(str(caught.value)) < 240
    assert settings.__annotations__["pair"] is annotation


def test_unreadable_spec_still_has_a_diagnostic_in_quiet_mode(tmp_path: Path) -> None:
    spec = tmp_path / "quiet.spec"
    spec.write_text("DEMO unknown", encoding="utf-8")
    result = run_cli({}, "check", str(spec), "--quiet")
    assert result.returncode == 1 and not result.stdout
    assert "unknown type" in result.stderr


def test_third_party_cli_error_is_one_bounded_line(tmp_path: Path) -> None:
    source = tmp_path / "sample_settings.py"
    source.write_text("raise TypeError('SYNTHETIC_\\n' + 'x' * 1400 + '_TAIL')", encoding="utf-8")
    result = run_cli({}, "check", "sample_settings:Settings", cwd=tmp_path)
    assert result.returncode == 1 and not result.stdout
    assert len(result.stderr) < 550 and len(result.stderr.splitlines()) == 1
    assert "SYNTHETIC_" in result.stderr and "_TAIL" not in result.stderr


def test_output_adapter_error_is_bounded_and_does_not_replace_the_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from envread._cli import main

    class Adapter(StringIO):
        def write(self, text: str) -> int:
            raise OSError(errno.EIO, "ADAPTER_\r" + "X" * 1400 + "_TAIL")

    problem, diagnostic = Adapter(), StringIO()
    monkeypatch.setattr(sys, "stdout", problem)
    monkeypatch.setattr(sys, "stderr", diagnostic)
    monkeypatch.delenv("DEMO_ENVREAD_R8", raising=False)
    assert main(["get", "DEMO_ENVREAD_R8", "--default", "sample"]) == 1
    rendered = diagnostic.getvalue()
    assert "ADAPTER_" in rendered and "_TAIL" not in rendered
    assert len(rendered) < 220 and "\r" not in rendered
    assert sys.stdout is problem and not problem.closed
