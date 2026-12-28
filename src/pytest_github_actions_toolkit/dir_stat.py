import os
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import InitVar, dataclass, field
from enum import StrEnum
from itertools import chain
from pathlib import Path
from typing import Self


@dataclass(frozen=True)
class StatResultDiff:
    """Differences between two calls to os.stat(), with a minimal repr including only the changed fields."""

    a: os.stat_result
    b: os.stat_result

    def __bool__(self) -> bool:
        return self.a != self.b

    def zip(self) -> list[tuple[str, float, float]]:
        return [(key, x, y) for key, x, y in zip(self.a.__match_args__, self.a, self.b)]

    def __repr__(self) -> str:
        return ", ".join(f"{key}: {x} => {y}" for key, x, y in self.zip() if x != y)


class Change(StrEnum):
    removed = "removed"
    added = "added"
    modified = "modified"
    unchanged = "unchanged"


_CHANGE_WIDTH = max(len(s) for s in Change) + 2


type Changes = tuple[Change, StatResultDiff | None]


class StatusMap(dict[Path, Changes]):
    """A mapping of Path to information about its Changes, but with a nicer repr."""

    def __repr__(self) -> str:
        return "\n".join(
            f"{record[0] + ':':{_CHANGE_WIDTH}}{location!s}{' ' + repr(record[1]) if record[1] is not None else ''}"
            for location, record in self.items()
        )


@dataclass
class TreeRecording:
    """Record stat() for each item in a directory tree, so it can be compared against another recording later."""

    path: Path
    include_directories: InitVar[bool] = True
    data: Mapping[Path, os.stat_result] = field(init=False)

    def __post_init__(self, include_directories: bool) -> None:
        self.data = {
            location.relative_to(self.path): location.stat() for location in self.path.rglob("*") if location.is_file() or include_directories
        }

    def compare(self, other: Self, include_unchanged: bool = False) -> StatusMap:
        """Compare this recording against another one, producing a mapping of changes for each Path."""
        all_paths = set(chain(self.data.keys(), other.data.keys()))

        result: StatusMap = StatusMap()

        for path in all_paths:
            if path in self.data and path in other.data:
                # both have this path, compare their metadata
                if stat_differences := StatResultDiff(self.data[path], other.data[path]):
                    result[path] = (Change.modified, stat_differences)
                elif include_unchanged:
                    result[path] = (Change.unchanged, None)

            elif path in self.data:
                # left side only
                result[path] = (Change.removed, None)

            else:
                # right side only
                result[path] = (Change.added, None)

        return result


@contextmanager
def changes(path: Path) -> Generator[dict[Path, Changes]]:
    """Record a directory tree twice, producing a mapping of changes made to all contents during the context manager."""
    a = TreeRecording(path)
    status: StatusMap = StatusMap()

    try:
        yield status

    finally:
        b = TreeRecording(path)

        status.update(a.compare(b))
