r"""Read ``.env`` files: a documented subset of python-dotenv 1.x syntax.

Supported, matching ``dotenv_values`` / ``load_dotenv``: blank lines, ``#`` comment
lines, an optional ``export`` keyword, ``KEY=value`` with spaces allowed around ``=``;
unquoted values (trimmed, an inline comment needs whitespace before ``#``); single
quotes (literal, only ``\'`` and ``\\`` are escapes, and ``${`` is refused because
the two references disagree on it); double quotes (escapes
``\\ \' \" \a \b \f \n \r \t \v``); and ``${NAME}`` / ``${NAME:-default}``
expansion in unquoted and double-quoted values. A bare ``KEY`` with no ``=`` is
skipped. Anything else, such as multi-line quoted values or other ``${...}`` forms,
raises :class:`DotenvError` naming the line, instead of being guessed at.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Mapping

from ._dotenv_value import Expand, parse_value
from ._errors import DotenvError
from ._textfile import MAX_INPUT, read_text

_LINE = re.compile(r"\s*(?:export\s+)?(?P<key>[^=#\s'\"]+)\s*(?:=(?P<rest>.*))?")
_WINDOWS_MAX = 32767


def _entries(text: str, path: str | None) -> list[tuple[int, str, str, bool]]:
    """Return ``(line, key, value, expandable)`` for every assignment line."""
    entries = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _LINE.fullmatch(line)
        if match is None:
            raise DotenvError("expected KEY=value", number, path)
        rest = match.group("rest")
        if rest is None:
            continue
        try:
            value, expandable = parse_value(rest)
        except ValueError as exc:
            raise DotenvError(str(exc), number, path) from None
        entries.append((number, match.group("key"), value, expandable))
    return entries


def _resolve(
    text: str, path: str | None, environ: Mapping[str, str], file_first: bool
) -> dict[str, str]:
    if len(text) > MAX_INPUT:
        raise DotenvError("input exceeds 16777216 characters", 1, path)
    values: dict[str, str] = {}
    total = 0
    for number, key, raw, expandable in _entries(text, path):
        lookup = Expand(values, environ, file_first)
        try:
            value = lookup.expand(raw) if expandable else raw
            if len(value) > 1_048_576:
                raise ValueError("expanded value exceeds 1048576 characters")
            total += len(key) + len(value)
            if total > 8_388_608:
                raise ValueError("assignments exceed 8388608 characters")
            values[key] = value
        except ValueError as exc:
            raise DotenvError(str(exc), number, path) from None
    return values


def parse_dotenv(text: str, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Parse ``.env`` text into a dict, like python-dotenv's ``dotenv_values``.

    >>> parse_dotenv("PORT=42", environ={})
    {'PORT': '42'}

    ``${NAME}`` resolves against earlier keys in the text first, then ``environ``
    (``os.environ`` by default); an unknown name expands to ``""``.
    """
    return _resolve(text, None, os.environ if environ is None else environ, True)


def read_dotenv(
    path: str | os.PathLike[str], environ: Mapping[str, str] | None = None
) -> dict[str, str]:
    """Read and parse a UTF-8 ``.env`` file without touching the environment.

    >>> from pathlib import Path
    >>> from tempfile import TemporaryDirectory
    >>> with TemporaryDirectory() as tmp:
    ...     cfg = Path(tmp) / "settings.txt"
    ...     _ = cfg.write_text("COUNT=2", encoding="utf-8")
    ...     read_dotenv(cfg, environ={})
    {'COUNT': '2'}
    """
    text = read_text(path)
    return _resolve(text, os.fspath(path), os.environ if environ is None else environ, True)


def load_dotenv(path: str | os.PathLike[str], *, override: bool = False) -> dict[str, str]:
    """Copy the variables of a ``.env`` file into ``os.environ``; return what was set.

    >>> from pathlib import Path
    >>> from tempfile import TemporaryDirectory
    >>> from unittest.mock import patch
    >>> with TemporaryDirectory() as tmp, patch.object(os, "environ", {}):
    ...     cfg = Path(tmp) / "settings.txt"
    ...     _ = cfg.write_text("COUNT=2", encoding="utf-8")
    ...     load_dotenv(cfg)
    {'COUNT': '2'}

    Like python-dotenv, variables that are already set win unless ``override=True``,
    and the same precedence applies to ``${NAME}`` expansion. On Windows an entry
    whose ``NAME=value`` exceeds 32,767 UTF-16 code units cannot be stored in the process
    environment, so it raises :class:`DotenvError` before anything is written.
    """
    name = os.fspath(path)
    text = read_text(path)
    values = _resolve(text, name, os.environ, override)
    lines = {key: number for number, key, *_ in _entries(text, name)}
    chosen: dict[str, str] = {}
    for key, value in values.items():
        if "\0" in key:
            raise DotenvError("variable name contains a null character", lines[key], name)
        if not override and key in os.environ:
            continue
        if "\0" in value:
            raise DotenvError("variable value contains a null character", lines[key], name)
        if sys.platform == "win32":
            units = len((key + "=" + value).encode("utf-16-le", "surrogatepass")) // 2
            if units > _WINDOWS_MAX:
                raise DotenvError("entry exceeds 32767 UTF-16 code units", lines[key], name)
        chosen[key] = value
    os.environ.update(chosen)
    return chosen


def read_layer(path: str | os.PathLike[str]) -> dict[str, str]:
    """Parse a file the way :func:`load_dotenv` would see it, without writing anything."""
    text = read_text(path)
    return _resolve(text, os.fspath(path), os.environ, False)
