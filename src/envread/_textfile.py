"""Read the UTF-8 input shared by dotenv files and plain-text specs."""

from __future__ import annotations

import os
from pathlib import Path

from ._errors import DotenvError

MAX_INPUT = 16_777_216


def read_text(path: str | os.PathLike[str]) -> str:
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise DotenvError("file exceeds 16777216 bytes", 1, os.fspath(path))
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        prefix = error.object[: error.start]
        line = 1 + prefix.count(b"\r") + prefix.count(b"\n") - prefix.count(b"\r\n")
    raise DotenvError("expected UTF-8 text", line, os.fspath(path))
