"""Checks that need more than one file: a run against its set, and IDs against a snapshot."""

import re
from collections.abc import Set
from pathlib import Path

from story_search.eval.loader import InvalidFileError, Problem, load_eval_set, load_search_run
from story_search.eval.models import EvalSet, SearchRun

type StoryKey = tuple[str, int]

_STORY_FILE = re.compile(r"([a-z]{2,}-[0-9]{2,})(-.*)?\.md", re.IGNORECASE)


def validate_files(
    set_path: Path, run_paths: list[Path], stories_dir: Path | None
) -> list[Problem]:
    """Every problem found in the set, the runs and, if a folder is given, their story IDs."""
    problems: list[Problem] = []
    known: Set[StoryKey] | None = None
    if stories_dir is not None:
        try:
            files = find_story_files(stories_dir)
        except InvalidFileError as error:
            problems += error.problems
        else:
            known = files.keys()
            problems += check_story_files(files)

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


def check_set_stories(path: Path, eval_set: EvalSet, known: Set[StoryKey]) -> list[Problem]:
    return [
        Problem(path, f"no story file for {item.story}", row.id, f"relevant.{index}.story")
        for row in eval_set.rows
        for index, item in enumerate(row.relevant)
        if story_key(item.story) not in known
    ]


def check_run_stories(path: Path, run: SearchRun, known: Set[StoryKey]) -> list[Problem]:
    return [
        Problem(path, f"no story file for {story}", result.row, f"stories.{index}")
        for result in run.results
        for index, story in enumerate(result.stories)
        if story_key(story) not in known
    ]


def story_key(story_id: str) -> StoryKey:
    """Prefix and number, so AC-01, AC-001 and ac-001 are the same story."""
    prefix, number = story_id.split("-")
    return prefix.upper(), int(number)


def find_story_files(folder: Path) -> dict[StoryKey, list[Path]]:
    """Files named "<ID>-*.md" or "<ID>.md" in the folder and its subfolders, by story."""

    def fail(error: OSError) -> None:
        path = Path(error.filename) if error.filename else folder
        raise InvalidFileError([Problem(path, error.strerror or str(error))]) from error

    files: dict[StoryKey, list[Path]] = {}
    for directory, _, names in folder.walk(on_error=fail):
        for name in names:
            if match := _STORY_FILE.fullmatch(name):
                files.setdefault(story_key(match[1]), []).append(directory / name)
    if not files:
        raise InvalidFileError([Problem(folder, 'no story files named "<ID>-*.md"')])
    return files


def check_story_files(files: dict[StoryKey, list[Path]]) -> list[Problem]:
    """Each story must have only one file."""
    problems: list[Problem] = []
    for (prefix, number), paths in sorted(files.items()):
        first, *others = sorted(paths)
        problems += [
            Problem(path, f"same story as {first} ({prefix}-{number:02})") for path in others
        ]
    return problems
