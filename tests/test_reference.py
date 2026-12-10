"""Check the documented common grammar against the pinned upstream definitions."""

from __future__ import annotations

import ast
import hashlib
import json
import random
import re
from pathlib import Path

import pytest

from envread import Env, parse_dotenv

ROOT = Path(__file__).parent


def read_pin(name: str) -> str:
    pins = json.loads((ROOT / "source-manifest.json").read_bytes())
    entry = next(row for row in pins if row["file"] == name)
    path = ROOT / "_upstream" / name
    if not path.exists():
        pytest.skip("fetch the pinned reference snapshots to run this comparison")
    data = path.read_bytes()
    assert len(data) == entry["size"]
    assert hashlib.sha256(data).hexdigest() == entry["sha256"]
    return data.decode("utf-8")


def test_upstream_key_pattern_and_shared_assignments() -> None:
    tree = ast.parse(read_pin("dotenv_parser.txt"))
    pattern = next(
        node.value.args[0]
        for node in tree.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "_unquoted_key"
        and isinstance(node.value, ast.Call)
    )
    assert isinstance(pattern, ast.Constant) and isinstance(pattern.value, str)
    rng = random.Random(20261210)
    for _ in range(512):
        key = "".join(rng.choices("ABCDEF0123456789_", k=rng.randrange(1, 21)))
        assert re.fullmatch(pattern.value, key) is not None
        assert parse_dotenv(f"{key}=demo", environ={}) == {key: "demo"}


def test_cpython_getenv_delegates_to_mapping_get() -> None:
    tree = ast.parse(read_pin("cpython_os.txt"))
    func = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "getenv")
    returned = next(n for n in func.body if isinstance(n, ast.Return))
    assert isinstance(returned.value, ast.Call)
    assert ast.unparse(returned.value) == "environ.get(key, default)"
    fixture = {"A": "", "B": "2"}
    reader = Env(fixture)
    for name in ("A", "B", "MISSING"):
        assert reader.raw(name) == fixture.get(name)
