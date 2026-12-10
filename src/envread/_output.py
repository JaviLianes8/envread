"""Finish each CLI write before the interpreter can retry it during shutdown."""

from __future__ import annotations

import errno
import os
import stat
import sys
from contextlib import suppress
from typing import TextIO

from ._diagnostics import excerpt


class OutputFailure(Exception):
    def __init__(self, stream: TextIO | None, cause: OSError, *, standard_output: bool) -> None:
        self.stream = stream
        self.cause = cause
        self.standard_output = standard_output


def write(stream: TextIO | None, text: str, *, standard_output: bool = False) -> None:
    if stream is None or stream.closed:
        description = (
            "standard output is unavailable" if standard_output else "stderr is unavailable"
        )
        raise OutputFailure(stream, OSError(description), standard_output=standard_output)
    try:
        stream.write(text)
        stream.flush()
    except UnicodeEncodeError:
        cause = OSError("cannot encode text for the output stream")
        raise OutputFailure(stream, cause, standard_output=standard_output) from None
    except OSError as error:
        raise OutputFailure(stream, error, standard_output=standard_output) from None


def stdout(text: str) -> None:
    write(sys.stdout, text, standard_output=True)


def _descriptor(stream: TextIO | None) -> int | None:
    if stream is None or stream.closed:
        return None
    try:
        return stream.fileno()
    except (AttributeError, OSError, ValueError):
        return None


def _discard(stream: TextIO | None, fd: int | None) -> None:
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
    if not closed and error.standard_output:
        try:
            write(sys.stderr, f"envread: output failed: {excerpt(cause.strerror or str(cause))}\n")
        except OutputFailure as secondary:
            _discard(secondary.stream, _descriptor(secondary.stream))
    return 1
