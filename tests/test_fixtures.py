"""The fixture stories load with plain INSERTs, match their files and can be found."""

import hashlib
import re
from typing import LiteralString

from conftest import FIXTURES_DIR, Connection

STORY_FILES = sorted((FIXTURES_DIR / "stories").glob("*.md"))


def codes(conn: Connection, query: LiteralString, *params: object) -> set[str]:
    return {row["sto_code"] for row in conn.execute(query, params)}


def test_there_are_eight_to_ten_fixture_files() -> None:
    assert 8 <= len(STORY_FILES) <= 10


def test_fixture_files_follow_the_entry_format() -> None:
    fields = ["Status", "Period", "Level", "What happened", "Result", "Related", "Note", "Use"]
    fields += ["Tags", "Source"]
    for path in STORY_FILES:
        text = path.read_text()
        assert re.match(rf"# {path.stem} · .+\nLast updated: \d{{4}}-\d\d-\d\d \d\d:\d\d, ", text)
        found = re.findall(r"^- ([A-Za-z ]+): ", text, re.MULTILINE)
        assert found == [f for f in fields if f in found], f"{path.name}: fields out of order"
        assert {"Status", "Period", "Level", "What happened", "Use", "Tags", "Source"} <= set(found)


def test_all_fixture_stories_load(stories: Connection) -> None:
    assert codes(stories, "SELECT sto_code FROM story") == {p.stem for p in STORY_FILES}


def test_content_hashes_match_the_files(stories: Connection) -> None:
    stored = {
        row["sto_code"]: row["sto_content_hash"]
        for row in stories.execute("SELECT sto_code, sto_content_hash FROM story")
    }
    expected = {p.stem: hashlib.sha256(p.read_bytes()).hexdigest() for p in STORY_FILES}
    assert stored == expected, "tests/fixtures/stories.sql is out of step with the story files"


def test_keyword_search_finds_stemmed_words(stories: Connection) -> None:
    found = codes(
        stories,
        "SELECT sto_code FROM story WHERE sto_search_vector @@ websearch_to_tsquery('english', %s)",
        "migrating PostgreSQL",
    )
    assert found == {"LO-01"}


def test_tags_filter(stories: Connection) -> None:
    found = codes(stories, "SELECT sto_code FROM story WHERE sto_tags @> %s", ["leadership"])
    assert found == {"CL-02", "CL-03", "LO-01", "RO-01"}


def test_years_filter(stories: Connection) -> None:
    found = codes(
        stories,
        "SELECT sto_code FROM story WHERE sto_year_start <= %s AND sto_year_end >= %s",
        2021,
        2021,
    )
    assert found == {"LO-01", "LO-02", "LO-03"}
