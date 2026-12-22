"""The evaluation file formats: the fixtures are valid, and each rule has a failing case."""

from collections.abc import Callable
from pathlib import Path

import pytest

from story_search.cli import main
from story_search.eval.loader import InvalidFileError, load_eval_set, load_search_run
from story_search.eval.validate import find_story_files, validate_files

from conftest import FIXTURES_DIR

SET_FILE = FIXTURES_DIR / "eval" / "eval-set.yaml"
RUN_FILE = FIXTURES_DIR / "eval" / "2026-12-21-keyword.yaml"
STORIES_DIR = FIXTURES_DIR / "stories"

type Breaker = Callable[[Path, str, str], Path]


@pytest.fixture
def broken(tmp_path: Path) -> Breaker:
    """Copy a file with one piece of text, which must occur in it, replaced once."""

    def copy(source: Path, old: str, new: str) -> Path:
        text = source.read_text(encoding="utf-8")
        assert old in text
        target = tmp_path / source.name
        target.write_text(text.replace(old, new, 1), encoding="utf-8")
        return target

    return copy


def problems(set_file: Path = SET_FILE, *runs: Path, stories: Path | None = None) -> list[str]:
    """The problems found, without the leading file path."""
    found = validate_files(set_file, list(runs), stories)
    return [str(problem).removeprefix(f"{problem.file}: ") for problem in found]


def test_the_fixture_files_are_valid() -> None:
    assert problems(SET_FILE, RUN_FILE, stories=STORIES_DIR) == []


def test_loaded_files_keep_their_values() -> None:
    eval_set = load_eval_set(SET_FILE)
    assert [row.id for row in eval_set.rows] == ["E01", "E02", "E03", "E04", "E05", "E06"]
    assert {row.language for row in eval_set.rows} == {"en", "de"}
    assert eval_set.rows[4].type == "-"
    assert eval_set.rows[0].relevant[1].grade == "partial"

    run = load_search_run(RUN_FILE)
    assert run.results[1].stories == ["LO-03", "LO-02", "CL-01", "LO-01", "RO-02"]
    assert run.results[0].skipped_non_story_hits is None


E04_RELEVANT = "relevant:\n      - {story: RO-03, grade: strong}"


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("version: 1\n", "", "version: Field required"),
        ("version: 1", "version: one", "version: Input should be a valid integer"),
        ("version: 1", "version: 0", "version: Input should be greater than or equal to 1"),
        ("created: 2026-12-21", "created: soon", "created: Input should be a valid date"),
        ("created: 2026-12-21", "created: 20261221", "created: should be written as YYYY-MM-DD"),
        ("snapshot: 2026-12-20\n", "", "snapshot: Field required"),
        ("note: Fictional", "remark: Fictional", "remark: Extra inputs are not permitted"),
        ("id: E02", "id: E01", "duplicate row id: E01"),
        ("id: E02", "id: R2", "row R2: id: String should match pattern"),
        ("  - id: E02\n    req", "  - req", "row #2: id: Field required"),
        (
            "requirement: You stay calm when production is on fire",
            'requirement: " "',
            "row E05: requirement: String should have at least 1 character",
        ),
        ("language: de", "language: fr", "row E03: language: Input should be 'en' or 'de'"),
        ("lead R1", "lead", "row E01: source: String should match pattern"),
        ("type: must", "type: maybe", "row E01: type: Input should be 'must', 'nice' or '-'"),
        (E04_RELEVANT, "relevant: []", "row E04: relevant: List should have at least 1 item"),
        ("story: LO-01", "story: CL-01", "row E01: relevant: duplicate story: CL-01"),
        ("story: CL-01", "story: cl-1", "row E01: relevant.0.story: String should match pattern"),
        (
            "CL-01, grade: strong",
            "CL-01, grade: weak",
            "row E01: relevant.0.grade: Input should be 'strong' or 'partial'",
        ),
        ('type: "-"', "type: -", 'needs quotes: type: "-"'),
        ("version: 1", "version: 1\nversion: 2", 'line 3: duplicate key "version"'),
        ("created: 2026-12-21", "created: 2026-13-01", "invalid YAML: month must be in 1..12"),
    ],
)
def test_broken_sets_are_rejected(broken: Breaker, old: str, new: str, expected: str) -> None:
    found = problems(broken(SET_FILE, old, new))
    assert len(found) == 1
    assert expected in found[0]


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("method: keyword\n", "", "method: Field required"),
        ("+01:00", "", "run_at: Input should have timezone info"),
        ("snapshot: 2026-12-20\n", "", "snapshot: Field required"),
        ("set_version: 1\n", "", "set_version: Field required"),
        ("note: Fictional", "remark: Fictional", "remark: Extra inputs are not permitted"),
        ("[CL-03]", "[CL-3]", "row E05: stories.0: String should match pattern"),
        ("[RO-02, CL-01]", "[RO-02, RO-02]", "row E06: stories: duplicate story: RO-02"),
        (
            "LO-01, RO-02], skipped",
            "LO-01, RO-02, RO-01], skipped",
            "row E02: stories: List should have at most 5 items",
        ),
        (
            "hits: 2",
            "hits: -1",
            "row E02: skipped_non_story_hits: Input should be greater than or equal to 0",
        ),
        ("row: E02", "row: E01", "duplicate row: E01"),
        ("set_version: 1", "set_version: 2", "set_version: is 2, but the set is version 1"),
        ("snapshot: 2026-12-20", "snapshot: 2026-12-19", "snapshot: is 2026-12-19, but the set"),
        ("  - {row: E05, stories: [CL-03]}\n", "", "row E05: missing from the run"),
        (
            "  - {row: E06",
            "  - {row: E07, stories: []}\n  - {row: E06",
            "row E07: row: not in the evaluation set",
        ),
    ],
)
def test_broken_runs_are_rejected(broken: Breaker, old: str, new: str, expected: str) -> None:
    found = problems(SET_FILE, broken(RUN_FILE, old, new))
    assert len(found) == 1
    assert expected in found[0]


def test_every_problem_is_reported(broken: Breaker) -> None:
    text = SET_FILE.read_text(encoding="utf-8")
    everything = text.replace("grade: strong", "grade: weak")
    assert len(problems(broken(SET_FILE, text, everything))) == 6


def test_stories_without_a_file_are_reported(broken: Breaker) -> None:
    set_file = broken(SET_FILE, "story: CL-01", "story: ZZ-99")
    run_file = broken(RUN_FILE, "[CL-03]", "[ZZ-98]")
    assert problems(set_file, run_file, stories=STORIES_DIR) == [
        "row E01: relevant.0.story: no story file for ZZ-99",
        "row E05: stories.0: no story file for ZZ-98",
    ]


def test_story_file_names_match_in_any_case(tmp_path: Path) -> None:
    for name in ["CL-01-cut-latency.md", "lo-02-api-contracts.MD", "RO-03.md", "README.md"]:
        (tmp_path / name).touch()
    assert find_story_files(tmp_path).keys() == {("CL", 1), ("LO", 2), ("RO", 3)}


@pytest.fixture
def snapshot(tmp_path: Path) -> Path:
    """The fixture stories laid out like a real snapshot: nested, lower case, padded numbers."""
    folder = tmp_path / "snapshot"
    for story in STORIES_DIR.glob("*.md"):
        prefix, number = story.stem.lower().split("-")
        target = folder / prefix / "team" / f"{prefix}-{int(number):03}-made-up-title.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.touch()
    for other in ["index.md", "cl/context.md", "cl/team/index.md"]:
        (folder / other).touch()
    return folder


def test_nested_and_padded_story_files_match(snapshot: Path) -> None:
    assert len(find_story_files(snapshot)) == 9
    assert problems(SET_FILE, RUN_FILE, stories=snapshot) == []


def test_story_numbers_compare_by_value(broken: Breaker, snapshot: Path) -> None:
    assert problems(broken(SET_FILE, "story: CL-01", "story: CL-001"), stories=snapshot) == []
    found = problems(broken(SET_FILE, "story: CL-01", "story: CL-10"), stories=snapshot)
    assert found == ["row E01: relevant.0.story: no story file for CL-10"]


def test_two_files_for_one_story_are_a_problem(snapshot: Path) -> None:
    first = snapshot / "cl" / "team" / "cl-001-made-up-title.md"
    second = snapshot / "lo" / "CL-01-copy.md"
    second.touch()
    found = validate_files(SET_FILE, [], snapshot)
    assert [str(problem) for problem in found] == [f"{second}: same story as {first} (CL-01)"]


def test_a_folder_without_stories_is_a_problem(tmp_path: Path) -> None:
    assert problems(stories=tmp_path) == ['no story files named "<ID>-*.md"']
    assert problems(stories=tmp_path / "nowhere") == ["No such file or directory"]


def test_an_unreadable_file_is_a_problem(tmp_path: Path) -> None:
    with pytest.raises(InvalidFileError, match="No such file"):
        load_eval_set(tmp_path / "nowhere.yaml")
    empty = tmp_path / "empty.yaml"
    empty.touch()
    with pytest.raises(InvalidFileError, match="valid dictionary"):
        load_eval_set(empty)


def test_the_command_succeeds_on_valid_files(capsys: pytest.CaptureFixture[str]) -> None:
    args = ["eval", "validate", str(SET_FILE), "--run", str(RUN_FILE)]
    assert main([*args, "--stories", str(STORIES_DIR)]) == 0
    assert capsys.readouterr().out == f"{SET_FILE}: valid\n{RUN_FILE}: valid\n"


def test_the_command_fails_on_a_broken_file(
    broken: Breaker, capsys: pytest.CaptureFixture[str]
) -> None:
    path = broken(SET_FILE, "language: de", "language: fr")
    assert main(["eval", "validate", str(path)]) == 1
    assert capsys.readouterr().err == (f"{path}: row E03: language: Input should be 'en' or 'de'\n")


def test_wrong_usage_exits_with_2() -> None:
    with pytest.raises(SystemExit) as error:
        main(["eval", "validate"])
    assert error.value.code == 2
