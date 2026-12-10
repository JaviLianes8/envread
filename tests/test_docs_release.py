"""Examples in the guide and the public API are executable contracts."""

from __future__ import annotations

import doctest
import inspect
import re
import subprocess
import sys
from pathlib import Path

from procs import child_env

import envread


def test_export_examples() -> None:
    parser = doctest.DocTestParser()
    runner = doctest.DocTestRunner()
    for name in envread.__all__:
        value = getattr(envread, name)
        module = inspect.getmodule(value) or inspect.getmodule(type(value))
        assert module is not None
        doc = inspect.getdoc(value) or ""
        example = parser.get_doctest(doc, vars(module).copy(), name, None, 0)
        assert example.examples, name
        runner.run(example)
    assert not runner.summarize().failed


def test_guide_prompts() -> None:
    guide = (Path(__file__).resolve().parents[1] / "GUIDE.md").read_text("utf-8")
    blocks = re.findall(r"```pycon\n(.*?)```", guide, re.S)
    assert len(blocks) == 2
    runner = doctest.DocTestRunner()
    for block in blocks:
        runner.run(doctest.DocTestParser().get_doctest(block, {}, "guide", None, 0))
    assert not runner.summarize().failed


def test_readme_python_examples_use_only_sample_settings(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    blocks = re.findall(r"```python\n(.*?)```", (root / "README.md").read_text("utf-8"), re.S)
    assert len(blocks) == 4
    (tmp_path / ".env").write_text("DEMO_LABEL=green", encoding="utf-8")
    fixture = {
        "DATABASE_URL": "sample",
        "APP_DATABASE_URL": "sample",
        "API_KEY": "sample",
        "ALLOWED_HOSTS": "example.invalid",
    }
    run = subprocess.run(
        [sys.executable, "-c", "\n".join(blocks)],
        cwd=tmp_path,
        env=child_env(fixture),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert run.returncode == 0, run.stderr
