"""Load evaluation files from YAML, reporting every problem by file, row and field."""

from collections.abc import Hashable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from story_search.eval.models import EvalSet, SearchRun


@dataclass(frozen=True)
class Problem:
    """One thing wrong with a file; row and field are None where they don't apply."""

    file: Path
    message: str
    row: str | None = None
    field: str | None = None

    def __str__(self) -> str:
        place = [str(self.file)]
        if self.row is not None:
            place.append(f"row {self.row}")
        if self.field is not None:
            place.append(self.field)
        return f"{': '.join(place)}: {self.message}"


class InvalidFileError(Exception):
    """A file can't be read or breaks its format; `problems` lists everything found."""

    def __init__(self, problems: list[Problem]) -> None:
        super().__init__("\n".join(map(str, problems)))
        self.problems = problems


class _UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that rejects repeated keys, where PyYAML silently keeps the last one."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Hashable, Any]:
        seen: set[str] = set()
        for key_node, _ in node.value:
            if isinstance(key_node, yaml.ScalarNode):
                if key_node.value in seen:
                    raise yaml.constructor.ConstructorError(
                        None, None, f'duplicate key "{key_node.value}"', key_node.start_mark
                    )
                seen.add(key_node.value)
        return super().construct_mapping(node, deep)


def load_eval_set(path: Path) -> EvalSet:
    return _load(path, EvalSet, list_field="rows", id_field="id")


def load_search_run(path: Path) -> SearchRun:
    return _load(path, SearchRun, list_field="results", id_field="row")


def _load[M: BaseModel](path: Path, model: type[M], *, list_field: str, id_field: str) -> M:
    data = _read_yaml(path)
    try:
        return model.model_validate(data)
    except ValidationError as error:
        problems = [
            _problem(path, data, details, list_field, id_field) for details in error.errors()
        ]
        raise InvalidFileError(problems) from error


def _read_yaml(path: Path) -> object:
    try:
        return yaml.load(path.read_text(encoding="utf-8"), Loader=_UniqueKeyLoader)
    except OSError as error:
        raise InvalidFileError([Problem(path, error.strerror or str(error))]) from error
    except UnicodeDecodeError as error:
        raise InvalidFileError([Problem(path, "not UTF-8 text")]) from error
    except yaml.MarkedYAMLError as error:
        message = error.problem or "invalid YAML"
        if error.problem_mark is not None:
            message = f"line {error.problem_mark.line + 1}: {message}"
        if message.endswith("sequence entries are not allowed here"):
            message += ' (a value of - needs quotes: type: "-")'
        raise InvalidFileError([Problem(path, message)]) from error
    # A value that looks like a date but isn't one, e.g. 2026-13-01, is a ValueError.
    except (yaml.YAMLError, ValueError) as error:
        raise InvalidFileError([Problem(path, f"invalid YAML: {error}")]) from error


def _problem(
    path: Path, data: object, details: ErrorDetails, list_field: str, id_field: str
) -> Problem:
    location = details["loc"]
    message = details["msg"].removeprefix("Value error, ")
    row = None
    if len(location) >= 2 and location[0] == list_field and isinstance(location[1], int):
        row = _row_name(data, list_field, id_field, location[1])
        location = location[2:]
    field = ".".join(map(str, location)) or None
    return Problem(path, message, row, field)


def _row_name(data: object, list_field: str, id_field: str, index: int) -> str:
    """The row's own ID if it has one, otherwise its position, counted from 1."""
    rows = cast("dict[str, list[object]]", data)[list_field]
    row = rows[index]
    if isinstance(row, dict):
        row_id = cast("dict[str, object]", row).get(id_field)
        if isinstance(row_id, str):
            return row_id
    return f"#{index + 1}"
