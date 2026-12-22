# Code conventions

- Python 3.15, managed with uv. Run tools through uv: `uv run ruff check`, `uv run ruff format`, `uv run pyright`, `uv run squawk migrations/*.sql`, `uv run pytest --cov` (fails below 80% branch coverage). All must pass before committing.
- pyright is strict on `src/`. Avoid `# pyright: ignore`; fix the types instead.
- Database access uses psycopg 3 with plain SQL, no ORM. Queries are literal strings or built with `psycopg.sql`, never with string formatting.
- Schema conventions: `docs/adr/0003-schema-conventions.md` (prefixes, meta columns, UUIDv7 keys, constraint names). Add each new table's prefix to the list there.
- Migrations: `dbmate new <action>_<object>` creates one in `migrations/`; the rules are in ADR 0003. No database other than a local or CI one has run them yet, so they may still be edited; when one does, set the repository variable `MIGRATIONS_LOCKED` to `true`.
- Tests run against a throwaway database (`tests/conftest.py`); use the `conn` fixture, whose work is rolled back. Fixture stories are made up (`tests/fixtures/stories/NOTICE.txt`); keep them that way. After changing one, update `tests/fixtures/stories.sql` and its content hash.
- Git ignores `.env`, `data/` and snapshot folders as a safety net; real stories and evaluation files stay outside the repository (ADR 0004).
- Record design decisions as ADRs in `docs/adr/`, and user-facing changes in `CHANGELOG.md` under "Unreleased".
