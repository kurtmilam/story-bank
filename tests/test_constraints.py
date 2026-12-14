"""The schema's constraints, cascade and updated_at trigger behave as intended."""

from typing import Any

import psycopg
import pytest
from psycopg import sql

from conftest import Connection

VALID_STORY: dict[str, Any] = {
    "sto_code": "XY-01",
    "sto_employer": "Example Corp",
    "sto_title": "Example story",
    "sto_last_updated": "2026-01-01 10:00+01",
    "sto_status": "confirmed",
    "sto_status_date": None,
    "sto_period": "2020-01 to 2020-06",
    "sto_year_start": 2020,
    "sto_year_end": 2020,
    "sto_level": "Engineer",
    "sto_what_happened": "Something happened.",
    "sto_uses": ["resume"],
    "sto_source": "Made up for tests",
    "sto_content_hash": "0" * 64,
}


def insert_story(conn: Connection, **changes: Any) -> str:
    row = VALID_STORY | changes
    query = sql.SQL("INSERT INTO story ({}) VALUES ({}) RETURNING sto_id").format(
        sql.SQL(", ").join(map(sql.Identifier, row)),
        sql.SQL(", ").join(map(sql.Placeholder, row)),
    )
    result = conn.execute(query, row).fetchone()
    assert result is not None
    return str(result["sto_id"])


def insert_embedding(conn: Connection, sto_id: str, dims: int) -> None:
    conn.execute(
        "INSERT INTO story_embedding (sto_id, ste_model, ste_vector)"
        " VALUES (%s, 'text-embedding-3-small', array_fill(0.1::real, ARRAY[%s])::vector)",
        (sto_id, dims),
    )


def test_a_valid_story_is_accepted(conn: Connection) -> None:
    insert_story(conn)


def test_ids_are_uuid_v7(conn: Connection) -> None:
    sto_id = insert_story(conn)
    assert sto_id[14] == "7"


@pytest.mark.parametrize(
    "changes",
    [
        {"sto_code": "xy-1"},
        {"sto_status": "draft"},
        {"sto_status": "deepened"},
        {"sto_status_date": "2026-01-01"},
        {"sto_year_start": 2021, "sto_year_end": 2020},
        {"sto_uses": ["resume", "blog post"]},
        {"sto_content_hash": "not-a-hash"},
    ],
)
def test_invalid_stories_are_rejected(conn: Connection, changes: dict[str, Any]) -> None:
    with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
        insert_story(conn, **changes)


def test_story_codes_are_unique(conn: Connection) -> None:
    insert_story(conn)
    with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
        insert_story(conn)


def test_embedding_dimension_is_checked(conn: Connection) -> None:
    sto_id = insert_story(conn)
    with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
        insert_embedding(conn, sto_id, 3)


def test_one_embedding_per_story_and_model(conn: Connection) -> None:
    sto_id = insert_story(conn)
    insert_embedding(conn, sto_id, 1536)
    with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
        insert_embedding(conn, sto_id, 1536)


def test_embeddings_are_deleted_with_their_story(conn: Connection) -> None:
    sto_id = insert_story(conn)
    insert_embedding(conn, sto_id, 1536)
    conn.execute("DELETE FROM story")
    row = conn.execute("SELECT count(*) AS n FROM story_embedding").fetchone()
    assert row is not None
    assert row["n"] == 0


def updated_at_is_old(conn: Connection) -> bool:
    row = conn.execute("SELECT updated_at < '2001-01-01' AS old FROM story").fetchone()
    assert row is not None
    return bool(row["old"])


def test_updated_at_changes_only_when_something_changed(conn: Connection) -> None:
    insert_story(conn)
    conn.execute("UPDATE story SET updated_at = '2000-01-01'")
    assert updated_at_is_old(conn)

    conn.execute("UPDATE story SET sto_title = sto_title")
    assert updated_at_is_old(conn), "an update that changes nothing must keep updated_at"

    conn.execute("UPDATE story SET sto_title = 'Changed title'")
    assert not updated_at_is_old(conn), "a real change must set updated_at"
