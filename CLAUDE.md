# Code conventions

- Python 3.15, managed with uv. Run tools through uv: `uv run ruff check`, `uv run ruff format`, `uv run pyright`, `uv run squawk migrations/*.sql`, `uv run pytest`. All must pass before committing.
- pyright is strict on `src/`. Avoid `# pyright: ignore`; fix the types instead.
- Database access uses psycopg 3 with plain SQL, no ORM. Queries are literal strings or built with `psycopg.sql`, never with string formatting.
- Schema conventions: `docs/adr/0003-schema-conventions.md` (prefixes, meta columns, UUIDv7 keys, constraint names). Add each new table's prefix to the list there.
- Migrations: plain SQL in `migrations/`, starting with `SET LOCAL lock_timeout` and `statement_timeout`, one change per file, created with `dbmate new <action>_<object>` (e.g. `create_table_story`), each with a down section, checked with `dbmate up`, `dbmate down` and `dbmate up`. Migrations may be edited until a database other than a local or CI one has run them (see ADR 0003); none has yet. When one does, set the repository variable `MIGRATIONS_LOCKED` to `true`.
- Tests run against a throwaway database (`tests/conftest.py`); use the `conn` fixture, whose work is rolled back. Fixture stories are made up; keep them that way.
- No real story data, personal data or secrets in the repository: `.env`, `data/` and snapshot folders are ignored.
- Record design decisions as ADRs in `docs/adr/`, and user-facing changes in `CHANGELOG.md` under "Unreleased".
