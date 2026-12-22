# 0003 · Schema naming and migration conventions

Date: 2026-12-13 · Status: accepted

## Context
These conventions are shared by all of the owner's projects. This record lists the ones this repository follows, so they are visible in the repository itself.

## Decision
- Singular, snake_case table names, each with a short prefix declared in a table comment (`COMMENT ON TABLE story IS 'prefix: sto'`).
- Every column carries its table's prefix, except the meta columns. Key columns keep their name in every table (`sto_id` in `story` and in `story_embedding`).
- Meta columns on every table: `created_at` and `updated_at`, `timestamptz NOT NULL DEFAULT now()`. They come first in `CREATE TABLE`, then the ID. Columns added later go at the end.
- Primary key `<prefix>_id uuid NOT NULL DEFAULT uuidv7()` on every table. Natural keys go in their own column with a UNIQUE constraint.
- `updated_at` is kept current by the shared trigger function `set_updated_at()`, which leaves it alone when nothing else changed. The check is in the function, not in the trigger's WHEN clause, because PostgreSQL rejects WHEN conditions that refer to generated columns.
- Every constraint and index is named `<table>_<what>_<kind>`, where `<kind>` is `pkey`, `key`, `fkey`, `check`, `idx` or `trg`.
- Migrations are short, one change per file (one table, function or extension), with descriptive names after the timestamp: `create_table_story`, `add_column_story_<name>`.
- Migrations may be edited until a database other than a local development or CI database has run them; after that, every change is a new migration. No such database exists yet. The `Migration edits` workflow enforces this once the repository variable `MIGRATIONS_LOCKED` is set to `true`; a pull request labelled `edit-migrations` skips it, as a visible exception. Each migration is checked with up, down and up again.
- Column types: `NOT NULL` unless null has a meaning; `text` rather than `varchar(n)`; `timestamptz`; `numeric` for exact amounts; no enum types.
- Every foreign key column is indexed and states its `ON DELETE` behaviour. A table referring to the same table twice puts the role in front of the key: `parent_sto_id`.
- Each migration sets `lock_timeout` and `statement_timeout` first. Down sections are for development and CI only; a production rollback is a new migration.
- Migrations are linted with squawk in CI (`.squawk.toml`). Drops in down sections carry a `-- squawk-ignore` comment.
- Against tables with data: `CREATE INDEX CONCURRENTLY` in its own migration (`transaction:false`), constraints added `NOT VALID` then validated, renames done by expand and contract.

## Prefixes
| Table | Prefix |
|---|---|
| `story` | `sto` |
| `story_embedding` | `ste` |

## Consequences
This departs from the first design, where the story's natural ID (e.g. "CL-01") was the primary key: it is now `sto_code`, unique, and the import upserts on it. Join results never have clashing column names, which matters because the code uses plain SQL with dict rows.
