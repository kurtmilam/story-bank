# 0001 · Repository layout and names

Date: 2026-12-13 · Status: accepted

## Context
The repository needs a layout that keeps the parts of the search service apart, so search strategies and embedding providers can be swapped and compared.

## Decision
- Repository and distribution name `story-bank`; import package `story_search`, since the code searches the bank rather than being it.
- Layout under `src/story_search/`:
  - `api/`: HTTP API.
  - `search/`: keyword, vector and hybrid search as interchangeable strategies.
  - `embeddings/`: embedding provider interface and providers.
  - `ingest/`: parsing and importing the story bank.
  - `eval/`: the recall@5 runner.
  - `db/`: database access.
- `migrations/` holds plain SQL migrations, `tests/` the tests and fixtures, `docs/adr/` these records. `deploy/` will follow.
- Tooling: uv, ruff (lint and format), pyright (strict on `src/`), pytest, psycopg 3, pydantic, on Python 3.15.

## Consequences
The `src/` layout means tests always run against the installed package, not loose files. The repository and package names differ, which the README states.
