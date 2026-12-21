"""Checks that need more than one file: a run against its set, and IDs against a snapshot."""

import re
from pathlib import Path

from story_search.eval.loader import InvalidFileError, Problem, load_eval_set, load_search_run
from story_search.eval.models import EvalSet, SearchRun

_STORY_FILE = re.compile(r"([a-z]{2,}-[0-9]{2,})(-.*)?\.md", re.IGNORECASE)


def validate_files(
    set_path: Path, run_paths: list[Path], stories_dir: Path | None
) -> list[Problem]:
    """Every problem found in the set, the runs and, if a folder is given, their story IDs."""
    problems: list[Problem] = []
    known: set[str] | None = None
    if stories_dir is not None:
        try:
            known = story_ids_in(stories_dir)
        except InvalidFileError as error:
            problems += error.problems

    eval_set: EvalSet | None = None
    try:
        eval_set = load_eval_set(set_path)
    except InvalidFileError as error:
        problems += error.problems
    if eval_set is not None and known is not None:
        problems += check_set_stories(set_path, eval_set, known)

    for run_path in run_paths:
        try:
            run = load_search_run(run_path)
        except InvalidFileError as error:
            problems += error.problems
            continue
        if eval_set is not None:
            problems += check_run(run_path, run, eval_set)
        if known is not None:
            problems += check_run_stories(run_path, run, known)
    return problems


def check_run(path: Path, run: SearchRun, eval_set: EvalSet) -> list[Problem]:
    """A run must be made with this version of the set, on the same snapshot, for every row."""
    problems: list[Problem] = []
    if run.set_version != eval_set.version:
        message = f"is {run.set_version}, but the set is version {eval_set.version}"
        problems.append(Problem(path, message, field="set_version"))
    if run.snapshot != eval_set.snapshot:
        message = f"is {run.snapshot}, but the set was checked against {eval_set.snapshot}"
        problems.append(Problem(path, message, field="snapshot"))

    set_rows = [row.id for row in eval_set.rows]
    run_rows = [result.row for result in run.results]
    problems += [
        Problem(path, "not in the evaluation set", row, "row")
        for row in run_rows
        if row not in set_rows
    ]
    problems += [
        Problem(path, "missing from the run (use stories: [] if nothing was found)", row)
        for row in set_rows
        if row not in run_rows
    ]
    return problems


def check_set_stories(path: Path, eval_set: EvalSet, known: set[str]) -> list[Problem]:
    return [
        Problem(path, f"no story file for {item.story}", row.id, f"relevant.{index}.story")
        for row in eval_set.rows
        for index, item in enumerate(row.relevant)
        if item.story not in known
    ]


def check_run_stories(path: Path, run: SearchRun, known: set[str]) -> list[Problem]:
    return [
        Problem(path, f"no story file for {story}", result.row, f"stories.{index}")
        for result in run.results
        for index, story in enumerate(result.stories)
        if story not in known
    ]


def story_ids_in(folder: Path) -> set[str]:
    """IDs of the files named "<ID>-*.md" or "<ID>.md" directly in the folder, in upper case."""
    try:
        names = [path.name for path in folder.iterdir()]
    except OSError as error:
        raise InvalidFileError([Problem(folder, error.strerror or str(error))]) from error
    matches = (_STORY_FILE.fullmatch(name) for name in names)
    ids = {match[1].upper() for match in matches if match}
    if not ids:
        raise InvalidFileError([Problem(folder, 'no story files named "<ID>-*.md"')])
    return ids
