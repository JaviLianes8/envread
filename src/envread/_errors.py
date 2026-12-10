"""Exceptions raised when an environment variable is missing or malformed."""

from __future__ import annotations

from collections.abc import Iterable

from ._diagnostics import excerpt, quoted

MASK = "***"
"""What a secret value is replaced with in every message and attribute."""


class EnvError(Exception):
    """Base class for environment configuration errors.

    >>> isinstance(MissingEnvError("PORT"), EnvError)
    True
    """


class MissingEnvError(EnvError, KeyError):
    """A required variable is not set and no default was given.

    >>> MissingEnvError("PORT").name
    'PORT'

    Subclasses KeyError so existing ``except KeyError`` handlers keep working.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        # KeyError.__str__ quotes its argument, so build the message on Exception.
        Exception.__init__(self, f"required environment variable {quoted(name)} is not set")

    def __str__(self) -> str:
        return str(self.args[0])


class InvalidEnvError(EnvError, ValueError):
    """A variable is set but its value cannot be parsed as the requested type.

    >>> InvalidEnvError("SIZE", "x", "integer", secret=True).value
    '***'

    With ``secret=True`` the value never reaches the message or the ``value``
    attribute: both carry ``"***"`` instead, and ``reason`` must not quote it either.
    """

    def __init__(
        self,
        name: str,
        value: str,
        type_name: str,
        reason: str = "",
        *,
        secret: bool = False,
    ) -> None:
        self.name = name
        self.value = MASK if secret else value
        self.type_name = type_name
        self.reason = "" if secret else reason
        self.secret = secret
        self._mask_reason = False
        shown = MASK if secret else quoted(value)
        suffix = f": {excerpt(self.reason)}" if self.reason else ""
        # The message without the variable name, for reports that already show it.
        self.detail = f"not a valid {excerpt(type_name, 80)}: {shown}{suffix}"
        super().__init__(f"environment variable {quoted(name)} is {self.detail}")

    def masked(self) -> InvalidEnvError:
        """Return a copy of this error that hides the value."""
        return InvalidEnvError(self.name, MASK, self.type_name, secret=True)

    def _masked_reader_error(self) -> InvalidEnvError:
        # Internal parsers build position and type hints without quoting input values.
        result = InvalidEnvError(
            self.name, MASK, self.type_name, self.reason if self._mask_reason else ""
        )
        result.secret = True
        result.detail = f"not a valid {excerpt(self.type_name, 80)}: {MASK}"
        if result.reason:
            result.detail += f": {excerpt(result.reason)}"
        result.args = (f"environment variable {quoted(self.name)} is {result.detail}",)
        return result


def safe_invalid(name: str, value: str, type_name: str, reason: str) -> InvalidEnvError:
    """Keep a reason built exclusively from fixed text or known-safe parser metadata."""
    error = InvalidEnvError(name, value, type_name, reason)
    error._mask_reason = True
    return error


class EnvValidationError(EnvError, ValueError):
    """Several variables failed at once; ``errors`` holds every one of them.

    >>> EnvValidationError([MissingEnvError("PORT")]).errors[0].name
    'PORT'

    Raised by :func:`envread.load` after it has read every field, so a single run
    reports all missing and invalid variables instead of stopping at the first.
    """

    def __init__(self, errors: Iterable[MissingEnvError | InvalidEnvError]) -> None:
        self.errors: tuple[MissingEnvError | InvalidEnvError, ...] = tuple(errors)
        count = len(self.errors)
        noun = "variable" if count == 1 else "variables"
        lines = [f"{count} environment {noun} failed validation:"]
        lines.extend(f"  - {error}" for error in self.errors)
        super().__init__("\n".join(lines))


class DotenvError(EnvError, ValueError):
    """A ``.env`` file uses syntax outside the supported subset.

    >>> str(DotenvError("expected an assignment", 2))
    'line 2: expected an assignment'

    The message names the file and line but never quotes the offending value.
    """

    def __init__(self, reason: str, line: int, path: str | None = None) -> None:
        self.reason = reason
        self.line = line
        self.path = path
        where = f"{excerpt(path, 180)}:{line}" if path else f"line {line}"
        super().__init__(f"{where}: {excerpt(reason)}")
