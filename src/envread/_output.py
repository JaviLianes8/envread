"""Finish each CLI write before the interpreter can retry it during shutdown."""

from __future__ import annotations

import errno
import os
import stat
import sys
from contextlib import suppress
from typing import TextIO


class OutputFailure(Exception):
    def __init__(self, stream: TextIO, cause: OSError) -> None:
        self.stream = stream
        self.cause = cause


def write(stream: TextIO, text: str) -> None:
    try:
        stream.write(text)
        stream.flush()
    except OSError as error:
        raise OutputFailure(stream, error) from None


def stdout(text: str) -> None:
    write(sys.stdout, text)


def _descriptor(stream: TextIO) -> int | None:
    try:
        return stream.fileno()
    except (AttributeError, OSError, ValueError):
        return None


def _discard(stream: TextIO, fd: int | None) -> None:
    if fd is None or not (
        (stream is sys.__stdout__ and fd == 1) or (stream is sys.__stderr__ and fd == 2)
    ):
        return
    with suppress(OSError), open(os.devnull, "wb", buffering=0) as sink:
        os.dup2(sink.fileno(), fd)


def finish_failure(error: OutputFailure) -> int:
    stream, cause = error.stream, error.cause
    fd = _descriptor(stream)
    closed = isinstance(cause, BrokenPipeError) or cause.errno == errno.EPIPE
    if not closed and sys.platform == "win32" and cause.errno == errno.EINVAL and fd is not None:
        with suppress(OSError):
            closed = stat.S_ISFIFO(os.fstat(fd).st_mode)
    _discard(stream, fd)
    if not closed and stream is not sys.stderr:
        try:
            write(sys.stderr, f"envread: output failed: {cause.strerror or 'write error'}\n")
        except OutputFailure as secondary:
            _discard(secondary.stream, _descriptor(secondary.stream))
    return 1
