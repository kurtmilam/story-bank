"""Test harness: a throwaway database per test session, one transaction per test.

The session creates a fresh database, applies the migrations with dbmate and drops
the database at the end. Each test gets a connection inside a transaction that is
rolled back afterwards, so tests never see each other's rows.
"""

import os
import shutil
import subprocess
import uuid
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import DictRow, dict_row

ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS_DIR = ROOT / "migrations"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

type Connection = psycopg.Connection[DictRow]


def _read_env_file() -> dict[str, str]:
    """Read KEY=VALUE lines from .env, if there is one (CI sets the environment instead)."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return {}
    values: dict[str, str] = {}
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
    return values


def _admin_url() -> str:
    url = os.environ.get("DATABASE_URL") or _read_env_file().get("DATABASE_URL")
    if not url:
        pytest.exit("DATABASE_URL is not set: copy .env.example to .env", returncode=2)
    return url


def _with_database(url: str, name: str) -> str:
    parts = urlsplit(url)
    return urlunsplit(parts._replace(path=f"/{name}"))


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """URL of a fresh database with all migrations applied, dropped after the session."""
    dbmate = shutil.which("dbmate")
    if dbmate is None:
        pytest.exit("dbmate is not installed: see README.md", returncode=2)

    admin_url = _admin_url()
    name = f"story_bank_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(admin_url, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    url = _with_database(admin_url, name)
    try:
        migrate = [
            dbmate,
            "--url",
            url,
            "--migrations-dir",
            str(MIGRATIONS_DIR),
            "--no-dump-schema",
        ]
        subprocess.run(
            [*migrate, "--no-dump-schema", "up"],
            check=True,
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        yield url
    finally:
        with psycopg.connect(admin_url, autocommit=True) as admin:
            admin.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
            )


@pytest.fixture
def conn(database_url: str) -> Iterator[Connection]:
    """A connection whose work is rolled back after the test."""
    with psycopg.Connection[DictRow].connect(database_url, row_factory=dict_row) as connection:
        try:
            yield connection
        finally:
            connection.rollback()


@pytest.fixture
def stories(conn: Connection) -> Connection:
    """The connection with the fixture stories loaded."""
    conn.execute((FIXTURES_DIR / "stories.sql").read_bytes())
    return conn
