"""Argument definitions and stream-safe help for the checker."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, NoReturn

from ._output import stdout, write
from ._specfile import TYPE_HELP
from ._version import __version__

if TYPE_CHECKING:
    from _typeshed import SupportsWrite

EPILOG = """\
examples:
  envread check env.spec                     validate every variable in a spec file
  envread check myapp.settings:Settings      validate the fields of a dataclass
  envread check env.spec --env-file .env     layer a .env file under the environment
  envread check env.spec --format json       machine-readable report
  envread get PORT --type int --default 8080 print one parsed value
  envread get DEBUG --type bool              prints true or false

spec file format (one variable per line, # starts a comment):
  DATABASE_URL  secret
  PORT          int       optional
  DEBUG         bool      optional
  LOG_LEVEL     choice:debug,info,warning
  HOSTS         list:;

check exits 0 when every variable is valid and 1 otherwise. Successful values
are only shown with --show-values; failed values may appear in diagnostics.
Marked secrets are never shown in check reports. Only check supports --quiet.
get --secret masks errors, but a successful get still prints its result.
module:Class is imported with the current directory added to the import path.
"""


def _avoid_color_probe(options: dict[str, Any]) -> None:
    if sys.version_info >= (3, 14) and (sys.stdout is None or sys.stdout.closed):
        options["color"] = False


class _Formatter(argparse.RawDescriptionHelpFormatter):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        _avoid_color_probe(kwargs)
        super().__init__(*args, **kwargs)


class _Parser(argparse.ArgumentParser):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # Some argparse versions probe stdout in the formatter and parser separately.
        _avoid_color_probe(kwargs)
        super().__init__(*args, **kwargs)

    def _print_message(self, message: str, file: SupportsWrite[str] | None = None) -> None:
        if message:
            if file is None or file is sys.stderr:
                write(sys.stderr, message)
            elif file is sys.stdout:
                stdout(message)
            else:
                file.write(message)

    def print_help(self, file: SupportsWrite[str] | None = None) -> None:
        if file is None:
            stdout(self.format_help())
        else:
            self._print_message(self.format_help(), file)

    def error(self, message: str) -> NoReturn:
        hint = f"{self.prog}: invalid arguments; use --help for the accepted options\n"
        write(sys.stderr, self.format_usage() + hint)
        self.exit(1)


class _Version(argparse.Action):
    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: str | Sequence[Any] | None,
        option_string: str | None = None,
    ) -> NoReturn:
        stdout(f"envread {__version__}\n")
        parser.exit()


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--prefix", default="", help="prepend PREFIX to every name")
    parser.add_argument("--env-file", metavar="FILE", help="read FILE under the environment")
    parser.add_argument(
        "--empty-is-unset", action="store_true", help="treat variables set to '' as unset"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="envread",
        description="Validate and read typed environment variables.",
        epilog=EPILOG,
        formatter_class=_Formatter,
    )
    parser.add_argument(
        "--version", action=_Version, nargs=0, help="show the program version and exit"
    )
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)
    check = commands.add_parser(
        "check",
        help="validate a spec or dataclass",
        epilog=EPILOG,
        formatter_class=_Formatter,
    )
    check.add_argument("target", help="a spec file path, or module:Class for a dataclass")
    _common(check)
    check.add_argument("--format", choices=("text", "json"), default="text")
    check.add_argument(
        "--show-values",
        action="store_true",
        help="show successful values that are not marked secret",
    )
    check.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="hide validation reports; configuration errors still go to stderr",
    )
    get = commands.add_parser(
        "get",
        help="print one parsed value",
        epilog=EPILOG,
        formatter_class=_Formatter,
    )
    get.add_argument("name", help="the variable name (without --prefix)")
    get.add_argument("--type", default="str", help=f"one of {TYPE_HELP} (default str)")
    get.add_argument("--default", help="value to use when the variable is unset")
    get.add_argument(
        "--secret", action="store_true", help="mask errors; a successful result is still printed"
    )
    _common(get)
    return parser
