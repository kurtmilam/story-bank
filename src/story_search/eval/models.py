"""The evaluation set and search-run file formats (see ADR 0004)."""

from collections.abc import Iterable
from datetime import date
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

MAX_RANK = 5
"""A run lists at most this many stories per row, since the metric is recall@5."""


def _duplicates(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    repeated: dict[str, None] = {}
    for value in values:
        if value in seen:
            repeated[value] = None
        seen.add(value)
    return list(repeated)


def _no_duplicate_stories(stories: list[str]) -> list[str]:
    if repeated := _duplicates(stories):
        raise ValueError(f"duplicate story: {', '.join(repeated)}")
    return stories


def _not_a_number(value: object) -> object:
    """Pydantic would read a bare number as a Unix timestamp, e.g. 20261221 as 1970-08-23."""
    if isinstance(value, int | float):
        raise ValueError("should be written as YYYY-MM-DD, not as a number")
    return value


type RowId = Annotated[str, StringConstraints(pattern=r"^E[0-9]{2,}$")]
type StoryId = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2,}-[0-9]{2,}$")]
"""Same pattern as the check on story.sto_code."""
type Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
type Source = Annotated[str, StringConstraints(pattern=r"^\S+ R[0-9]+$")]
"""Application folder name and requirement number, e.g. "example-freight-backend-lead R3"."""
type PositiveInt = Annotated[int, Field(strict=True, ge=1)]
type Day = Annotated[date, BeforeValidator(_not_a_number)]
type Moment = Annotated[AwareDatetime, BeforeValidator(_not_a_number)]
"""A date and time with a UTC offset."""
type Count = Annotated[int, Field(strict=True, ge=0)]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RelevantStory(_Model):
    story: StoryId
    grade: Literal["strong", "partial"]


def _no_duplicate_relevant(relevant: list[RelevantStory]) -> list[RelevantStory]:
    _no_duplicate_stories([item.story for item in relevant])
    return relevant


class EvalRow(_Model):
    id: RowId
    requirement: Text
    language: Literal["en", "de"]
    source: Source
    type: Literal["must", "nice", "-"]
    relevant: Annotated[
        list[RelevantStory], Field(min_length=1), AfterValidator(_no_duplicate_relevant)
    ]


class EvalSet(_Model):
    version: PositiveInt
    created: Day
    snapshot: Day
    note: str | None = None
    rows: Annotated[list[EvalRow], Field(min_length=1)]

    @model_validator(mode="after")
    def _unique_row_ids(self) -> Self:
        if repeated := _duplicates(row.id for row in self.rows):
            raise ValueError(f"duplicate row id: {', '.join(repeated)}")
        return self


class RunResult(_Model):
    row: RowId
    stories: Annotated[
        list[StoryId], Field(max_length=MAX_RANK), AfterValidator(_no_duplicate_stories)
    ]
    skipped_non_story_hits: Count | None = None


class SearchRun(_Model):
    method: Text
    run_at: Moment
    snapshot: Day
    set_version: PositiveInt
    note: str | None = None
    results: list[RunResult]

    @model_validator(mode="after")
    def _unique_rows(self) -> Self:
        if repeated := _duplicates(result.row for result in self.results):
            raise ValueError(f"duplicate row: {', '.join(repeated)}")
        return self
