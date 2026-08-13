"""Command-line interface for Formmap."""

import argparse
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path

from formmap.config import load_plan
from formmap.report import write_bundle
from formmap.service import assess


def main(argv: Sequence[str] | None = None) -> int:
    """Run Formmap's read-only declared-plan check."""
    parser = argparse.ArgumentParser(prog="formmap")
    subcommands = parser.add_subparsers(dest="command", required=True)
    check_parser = subcommands.add_parser("check", help="validate a declared arrangement plan")
    check_parser.add_argument("plan", type=Path)
    build_parser = subcommands.add_parser(
        "build", help="write a declared arrangement review bundle"
    )
    build_parser.add_argument("plan", type=Path)
    build_parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args(argv)

    try:
        plan = load_plan(arguments.plan)
    except (KeyError, OSError, TypeError, ValueError, tomllib.TOMLDecodeError) as error:
        print(f"formmap: invalid plan: {error}", file=sys.stderr)
        return 1
    assessment = assess(plan)
    print(f"status: {assessment.status}")
    if assessment.unresolved_section_ids:
        print(f"unresolved declared sections: {', '.join(assessment.unresolved_section_ids)}")
    if arguments.command == "build":
        try:
            write_bundle(plan, assessment, arguments.output)
        except (FileExistsError, OSError) as error:
            print(f"formmap: could not write review bundle: {error}", file=sys.stderr)
            return 1
        print(f"wrote review bundle: {arguments.output.name}")
    return 0 if assessment.status == "declared" else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
