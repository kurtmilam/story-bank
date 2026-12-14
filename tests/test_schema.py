"""Smoke tests: pgvector is installed and the schema's objects exist."""

from typing import LiteralString

from conftest import Connection


def names(conn: Connection, query: LiteralString) -> set[str]:
    return {row["name"] for row in conn.execute(query)}


def test_pgvector_is_installed(conn: Connection) -> None:
    row = conn.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'").fetchone()
    assert row is not None


def test_tables_exist(conn: Connection) -> None:
    tables = names(
        conn,
        "SELECT tablename AS name FROM pg_tables WHERE schemaname = 'public'"
        " AND tablename <> 'schema_migrations'",
    )
    assert tables == {"story", "story_embedding"}


def test_tables_declare_their_prefix(conn: Connection) -> None:
    comments = {
        row["name"]: row["comment"]
        for row in conn.execute(
            "SELECT relname AS name, obj_description(oid, 'pg_class') AS comment"
            " FROM pg_class WHERE relname IN ('story', 'story_embedding')"
        )
    }
    assert comments == {"story": "prefix: sto", "story_embedding": "prefix: ste"}


def test_indexes_exist(conn: Connection) -> None:
    indexes = names(conn, "SELECT indexname AS name FROM pg_indexes WHERE schemaname = 'public'")
    assert {
        "story_pkey",
        "story_code_key",
        "story_search_vector_idx",
        "story_tags_idx",
        "story_employer_idx",
        "story_years_idx",
        "story_embedding_pkey",
        "story_embedding_story_model_key",
    } <= indexes


def test_constraints_exist(conn: Connection) -> None:
    constraints = names(
        conn,
        "SELECT conname AS name FROM pg_constraint"
        " WHERE conrelid IN ('story'::regclass, 'story_embedding'::regclass)",
    )
    assert {
        "story_pkey",
        "story_code_key",
        "story_code_check",
        "story_status_check",
        "story_status_date_check",
        "story_years_check",
        "story_uses_check",
        "story_content_hash_check",
        "story_embedding_pkey",
        "story_embedding_story_fkey",
        "story_embedding_story_model_key",
        "story_embedding_vector_dims_check",
    } <= constraints


def test_updated_at_triggers_exist(conn: Connection) -> None:
    triggers = names(conn, "SELECT tgname AS name FROM pg_trigger WHERE NOT tgisinternal")
    assert triggers == {"story_updated_at_trg", "story_embedding_updated_at_trg"}
