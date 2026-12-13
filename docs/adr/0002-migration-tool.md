# 0002 · Migration tool: dbmate

Date: 2026-12-13 · Status: accepted

## Context
The schema is written in plain SQL, and the project wants migrations as plain SQL files with an up and a down part, runnable the same way locally and in CI.

## Options
- **dbmate**: one static binary, plain SQL files with `-- migrate:up` and `-- migrate:down` sections, reads `DATABASE_URL`, independent of the application's language.
- **node-pg-migrate**: mature, but migrations are JavaScript and it would add Node.js to a Python project.
- **yoyo-migrations**: Python and plain SQL, but rollbacks live in separate files and it is less widely used.
- **Alembic**: the standard with SQLAlchemy, but migrations are Python and its strength is autogenerating from ORM models, which this project doesn't have.
- **Sqitch**: powerful dependency-based plans, but needs Perl and a separate plan file, which is more than this project needs.

## Decision
dbmate, with migrations in `migrations/`. The schema dump file is turned off (`DBMATE_NO_DUMP_SCHEMA=true`), so `pg_dump` is not needed locally.

## Consequences
Developers and CI need the dbmate binary (Homebrew locally, a pinned release in CI). The test harness uses dbmate too, so tests run against exactly what the migrations produce.
