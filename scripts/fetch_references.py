"""Refresh local reference snapshots from their pinned manifest."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / "tests"


def main() -> None:
    target = ROOT / "_upstream"
    target.mkdir(exist_ok=True)
    for entry in json.loads((ROOT / "source-manifest.json").read_bytes()):
        with urlopen(entry["url"], timeout=30) as response:
            data = response.read()
        if len(data) != entry["size"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(f"reference changed: {entry['file']}")
        (target / entry["file"]).write_bytes(data)


if __name__ == "__main__":
    main()
