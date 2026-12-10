"""Render diagnostic fragments on one line without changing the source data."""

from __future__ import annotations


def excerpt(value: str, limit: int = 120) -> str:
    pieces: list[str] = []
    remaining = limit
    for character in value:
        shown = character if character.isprintable() else repr(character)[1:-1]
        if len(shown) > remaining:
            return "".join(pieces) + "..."
        pieces.append(shown)
        remaining -= len(shown)
    return "".join(pieces)


def quoted(value: str, limit: int = 80) -> str:
    label = excerpt(repr(value[:limit]), limit + 2)
    if len(value) > limit:
        label += f"... ({len(value)} characters)"
    return label
