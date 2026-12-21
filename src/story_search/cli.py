"""The story-bank command."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from story_search.eval.validate import validate_files


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command; returns the exit code (argparse itself exits with 2 on wrong usage)."""
    args = _parser().parse_args(argv)
    set_path: Path = args.set
    run_paths: list[Path] = args.run
    stories_dir: Path | None = args.stories

    problems = validate_files(set_path, run_paths, stories_dir)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    for path in [set_path, *run_paths]:
        print(f"{path}: valid")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="story-bank")
    areas = parser.add_subparsers(required=True, metavar="AREA")
    evaluation = areas.add_parser("eval", help="work with evaluation files")
    commands = evaluation.add_subparsers(required=True, metavar="COMMAND")

    validate = commands.add_parser("validate", help="check an evaluation set and its runs")
    validate.add_argument("set", type=Path, metavar="SET", help="evaluation set (YAML)")
    validate.add_argument(
        "--run",
        type=Path,
        action="append",
        default=[],
        help="search run (YAML) to check against the set; can be repeated",
    )
    validate.add_argument(
        "--stories",
        type=Path,
        metavar="DIR",
        help='also check that every story ID has one file named "<ID>-*.md" in this folder'
        " or its subfolders; numbers may be padded",
    )
    return parser
