"""The ``envread`` command: validate a spec against the environment, or read one value."""

from __future__ import annotations

import argparse
import importlib
import os
import sys
from collections import ChainMap
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ._arguments import build_parser
from ._check import VarSpec, evaluate, evaluate_one
from ._diagnostics import excerpt, quoted
from ._dotenv import read_layer
from ._env import Env
from ._errors import EnvError
from ._output import OutputFailure, finish_failure, stdout, write
from ._reader import parse_value
from ._report import canonical, render_json, render_text, summary
from ._settings import specs_for
from ._specfile import SpecError, parse_type, read_spec


def _reader(args: argparse.Namespace) -> Env:
    source: Mapping[str, str] = os.environ
    if args.env_file:
        source = ChainMap(os.environ, read_layer(args.env_file))
    return Env(source, prefix=args.prefix, empty_is_unset=args.empty_is_unset)


def _specs(target: str) -> list[VarSpec]:
    if Path(target).is_file():
        return read_spec(target)
    module_name, colon, attr = target.partition(":")
    if not colon or not module_name or not attr:
        raise SpecError(f"{quoted(target)} is neither a spec file nor module:Class")
    if os.getcwd() not in sys.path:
        sys.path.insert(0, os.getcwd())
    obj: Any = importlib.import_module(module_name)
    for part in attr.split("."):
        obj = getattr(obj, part)
    return specs_for(obj)


def _check(args: argparse.Namespace) -> int:
    outcomes = evaluate(_specs(args.target), _reader(args))
    failed = any(outcome.failed for outcome in outcomes)
    if not args.quiet:
        render = render_json if args.format == "json" else render_text
        report = render(outcomes, args.show_values)
        if report:
            stdout(report + "\n")
        if args.format == "text":
            line = f"envread: {summary(outcomes)}\n"
            if failed:
                write(sys.stderr, line)
            else:
                stdout(line)
    return 1 if failed else 0


def _get(args: argparse.Namespace) -> int:
    parser, type_name = parse_type(args.type)
    spec = VarSpec(args.name, type_name, parser, required=args.default is None, secret=args.secret)
    outcome = evaluate_one(spec, _reader(args))
    if outcome.error is not None:
        raise outcome.error
    value = outcome.value
    if outcome.status == "unset":
        value = parse_value(parser, f"--default for {outcome.full_name}", args.default, args.secret)
    text = "\n".join(value) if isinstance(value, list) else canonical(value)
    stdout(text + "\n")
    return 0


def _run(argv: Sequence[str] | None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return _check(args) if args.command == "check" else _get(args)
    except (EnvError, SpecError, TypeError, ImportError, AttributeError, OSError) as exc:
        write(sys.stderr, f"envread: {excerpt(str(exc), 500)}\n")
        return 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line interface and return the process exit code."""
    try:
        return _run(argv)
    except OutputFailure as error:
        return finish_failure(error)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
