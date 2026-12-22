# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Project skeleton: uv project, package layout, ruff, pyright and pytest configuration.
- Local PostgreSQL with pgvector in Docker Compose, and dbmate migrations.
- Initial schema: `story` and `story_embedding`.
- Test harness with a throwaway database per test session, fictional fixture stories and schema tests.
- CI on GitHub Actions: lint, format check, type check, migrations up and down, and tests.
- Architecture decision records 0001 to 0003.
- CI check against edits to existing migrations, off until `MIGRATIONS_LOCKED` is set.
- Migration linting with squawk in CI; migrations set lock and statement timeouts.
- Evaluation set and search-run file formats, checked by `story-bank eval validate` (ADR 0004).
- `story-bank eval validate --stories` searches subfolders, ignores zero-padding in story numbers and reports two files for the same story.
- Monthly grouped Dependabot updates for Python packages, GitHub Actions and the Docker image; CI starts the database from `compose.yaml` and runs once per push.
- Security policy (`SECURITY.md`): vulnerabilities are reported privately through GitHub, and only the latest `main` is supported.
- Branch coverage of `src/` in CI, failing below 80% (pytest-cov).

### Changed
- The fixture stories and evaluation files use invented companies called "Example …", with new story codes (`CL`, `LO`, `RO`); a notice says that they are fictional.
- Dependencies are taken only once they are 7 days old: `exclude-newer` for uv, `cooldown` for Dependabot. `types-pyyaml` goes back to 6.0.12.20261206 for this.

### Security
- GitHub Actions are pinned to full commit SHAs, checkouts don't keep their credentials, and CI checks the dbmate download against a checksum.
