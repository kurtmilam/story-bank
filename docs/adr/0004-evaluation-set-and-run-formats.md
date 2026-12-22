# 0004 · Evaluation set and run formats

Date: 2026-12-21 · Status: accepted

## Context
Search methods are compared by recall@5 on requirements whose relevant stories are known. The evaluation set is written by hand, and runs may come from outside this code, so both need a fixed format and a check that finds mistakes before anything is scored.

## Decision

### Evaluation set
One YAML file. Example: `tests/fixtures/eval/eval-set.yaml`.

| Field | Meaning |
|---|---|
| `version` | Whole number from 1; raise it when the set changes |
| `created` | Date |
| `snapshot` | Date of the story snapshot the set was checked against |
| `note` | Optional |
| `rows[].id` | `E01`, `E02`, …; unique |
| `rows[].requirement` | The requirement as posted, in any language |
| `rows[].language` | `en` or `de` |
| `rows[].source` | Application folder name and requirement number, e.g. `example-freight-backend-lead R3` |
| `rows[].type` | `must`, `nice` or `"-"`; the dash needs quotes in YAML |
| `rows[].relevant` | At least one `{story, grade}`, with no story twice; `grade` is `strong` or `partial` |

### Search run
One YAML file per run, named `YYYY-MM-DD-<method>.yaml`. Example: `tests/fixtures/eval/2026-12-21-keyword.yaml`.

| Field | Meaning |
|---|---|
| `method` | e.g. `project_search`, `keyword`, `vector`, `hybrid`; free text, so a new method needs no code change |
| `run_at` | Date and time with a UTC offset |
| `snapshot` | Date of the story snapshot that was searched |
| `set_version` | `version` of the evaluation set used |
| `note` | Optional |
| `results[].row` | Row ID from the set; unique |
| `results[].stories` | Up to five different story IDs in rank order; `[]` if nothing was found |
| `results[].skipped_non_story_hits` | Optional; number of hits left out because they weren't stories |

- Story IDs are upper case and follow the same pattern as `story.sto_code`. Unknown fields and repeated keys are errors, so typing mistakes don't pass unnoticed.
- A run is pinned to a story snapshot and a set version. Both must equal the set's, and the run must have a result for every row of the set. Otherwise two runs could differ because the stories or the rows did, not the search.

### Validation
`story-bank eval validate SET [--run RUN]... [--stories DIR]`, a console script built with argparse; later commands can join it. It lists every problem it can find with file, row and field, and exits with 0 (valid), 1 (problems) or 2 (wrong usage).

`--stories` also checks that each story ID has a file in a snapshot folder:
- It searches the folder and its subfolders for files named `<ID>-*.md`, or `<ID>.md` as in the test fixtures. Other files, such as `index.md`, are ignored.
- IDs are compared by prefix, in upper or lower case, and by the number's value: snapshot files pad the number to three digits (`cl-001-….md`), the YAML files don't have to (`CL-01`).
- Two files for the same story are an error, whether or not the set or a run uses that story.

### Metric
Recall@5: for each row, the number of its relevant stories in the top five, divided by the number of its relevant stories or by five, whichever is smaller. The result is the average over all rows. The cap keeps a perfect score possible for rows with more than five relevant stories. Both grades count the same for now; they are kept so that a weighted score can be added without labelling again.

### Where the real files live
In a private folder outside this repository (`eval/eval-set.yaml`, `eval/runs/`), never committed: they hold real requirements and story IDs. `/eval/` is in `.gitignore` in case a copy lands in the repository root. The files here are made up.

## Options for the file format
- **YAML**: comfortable to write by hand, with comments, nested lists and text in any language. Its surprises (repeated keys, values read as another type) are caught by the loader and the models.
- **JSON**: strict, but tedious by hand and without comments.
- **CSV**: a list of graded stories per row doesn't fit in one table.
- **TOML**: readable by the standard library, but awkward for lists of nested records.

PyYAML reads the files: widely used, with type stubs, and nothing here writes YAML, so ruamel.yaml's round-trip editing isn't needed.

## Consequences
A change to the set or a new story snapshot means running the methods again before comparing them. Scoring isn't part of this decision's code; it can rely on files that passed validation.
