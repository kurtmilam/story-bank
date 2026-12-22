# story-bank

A Python service that takes a requirement from a job posting and returns the
best-matching stories from a story bank, using hybrid search: PostgreSQL
full-text search plus pgvector, combined by rank fusion and measured by recall@5.

Work in progress: this is the skeleton (tooling, database, schema and tests).
Nothing searches yet.

The story bank itself is private and is never stored in this repository. Tests use
made-up fixture stories in `tests/fixtures/stories/`, which describe nobody's
career. The real evaluation set and search runs stay outside the repository too; their formats are in
[ADR 0004](docs/adr/0004-evaluation-set-and-run-formats.md).

The repository is called `story-bank`; the Python package is `story_search`.

## Requirements

- [uv](https://docs.astral.sh/uv/)
- [Docker](https://www.docker.com/) with Compose
- [dbmate](https://github.com/amacneil/dbmate)

On macOS: `brew install uv dbmate`.

## Quick start

```sh
cp .env.example .env        # then set your own password in both places
uv sync                     # install Python and the dependencies
docker compose up -d --wait # start PostgreSQL with pgvector on 127.0.0.1
dbmate up                   # apply the migrations
uv run pytest               # run the tests
```

## Commands

| Command | What it does |
|---|---|
| `uv run ruff check` | Lint |
| `uv run ruff format` | Format (`--check` only reports) |
| `uv run pyright` | Type check (strict on `src/`) |
| `uv run squawk migrations/*.sql` | Lint the migrations |
| `uv run pytest` | Run the tests against a throwaway database |
| `uv run pytest --cov` | The same with branch coverage of `src/`; fails below 80%, as in CI |
| `uv run story-bank eval validate <set>` | Check an evaluation set; `--run <run>` (repeatable) also checks run files against it, `--stories <folder>` that every story ID has exactly one file in the folder or its subfolders |
| `dbmate up` | Apply pending migrations |
| `dbmate down` | Roll back the latest migration |
| `dbmate status` | List applied and pending migrations |
| `dbmate new <name>` | Create a new migration file in `migrations/` |
| `docker compose down` | Stop the database (add `-v` to delete its data) |

The tests create their own database next to `story_bank`, apply the migrations
with dbmate and drop it at the end; each test runs in a transaction that is
rolled back.

## Dependency updates

Dependabot opens one grouped pull request a month each for the Python packages
(`uv.lock`), the GitHub Actions and the Docker image in `compose.yaml`; CI tests
each of them, taking the database image from `compose.yaml`. No version younger
than 7 days is taken: Dependabot waits (`cooldown`), and uv refuses it
(`exclude-newer` in `pyproject.toml`).

Vulnerability alerts for Python packages and Actions come as soon as an advisory
is published. Dependabot raises none for Docker images. The cooldown doesn't
apply to security updates, but uv's cutoff may stop Dependabot from opening a
pull request for a Python fix younger than 7 days (reported in
[dependabot-core #16984](https://github.com/dependabot/dependabot-core/issues/16984),
not documented). If a fix is urgent, exempt that package by name with
`exclude-newer-package`, as shown in `pyproject.toml`, and run `uv lock`.

Updated by hand:
- dbmate (`DBMATE_VERSION` and `DBMATE_SHA256` in `.github/workflows/ci.yml`,
  changed together): check it when the monthly pull requests come in.
- A new PostgreSQL major version (the `-pg19` part of the image tag).

## Layout

| Path | Contents |
|---|---|
| `src/story_search/` | The package: `api/`, `search/`, `embeddings/`, `ingest/`, `eval/`, `db/` |
| `migrations/` | Plain SQL migrations for dbmate |
| `tests/` | Tests, fixture stories and their INSERTs |
| `docs/adr/` | Architecture decision records |

## License

MIT; see [LICENSE](LICENSE).
