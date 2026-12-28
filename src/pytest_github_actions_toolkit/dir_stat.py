import os
import stat
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from enum import StrEnum
from itertools import chain
from pathlib import Path
from typing import NamedTuple

type StatRecording = Mapping[Path, os.stat_result]


def record(path: Path, include_directories: bool = True) -> StatRecording:
    """Snapshot a directory tree by calling stat() on every item recursively."""
    return {
        location.relative_to(path): location.stat(follow_symlinks=False) for location in path.rglob("*") if location.is_file() or include_directories
    }


def file_type(mode: int) -> str:
    """String representation of a file's type, extracted from the mode. Used for pretty comparison."""
    if stat.S_ISDIR(mode):
        return "dir"
    elif stat.S_ISREG(mode):
        return "file"
    elif stat.S_ISLNK(mode):
        return "link"
    elif stat.S_ISBLK(mode):
        return "block-dev"
    elif stat.S_ISCHR(mode):
        return "char-dev"
    else:
        return f"UNKNOWN (mode {stat.S_IFMT(mode)})"


@dataclass(frozen=True)
class StatComparison:
    """Differences between two calls to os.stat(), with a minimal repr including only the changed fields."""

    a: os.stat_result
    b: os.stat_result

    def __bool__(self) -> bool:
        return self.a != self.b

    def zip(self) -> list[tuple[str, float | str, float | str]]:
        return [
            ("mode", stat.filemode(self.a.st_mode), stat.filemode(self.b.st_mode)),
            ("type", file_type(self.a.st_mode), file_type(self.b.st_mode)),
            ("inode", self.a.st_ino, self.b.st_ino),
            ("device", self.a.st_dev, self.b.st_dev),
            ("links", self.a.st_nlink, self.b.st_nlink),
            ("owner", self.a.st_uid, self.b.st_uid),
            ("group", self.a.st_gid, self.b.st_gid),
            ("size", self.a.st_size, self.b.st_size),
        ]

    def __repr__(self) -> str:
        return ", ".join(f"{key}: {x} => {y}" for key, x, y in self.zip() if x != y)


class Change(StrEnum):
    removed = "removed"
    added = "added"
    modified = "modified"
    unchanged = "unchanged"

    def __repr__(self) -> str:
        return str(self)


# Character columns to leave for repr
_CHANGE_COLUMN_WIDTH = max(len(s) for s in Change) + 2


class Changes(NamedTuple):
    change: Change
    details: StatComparison | None


type StatusMap = dict[Path, Changes]


def compare(before: StatRecording, current: StatRecording, include_unchanged: bool = False) -> StatusMap:
    """Compare a recording from 'before' against a 'current' recording, assessing Changes for each Path."""
    all_paths = set(chain(before.keys(), current.keys()))

    result: StatusMap = {}

    for path in all_paths:
        if path in before and path in current:
            # both have this path, compare their metadata
            if stat_differences := StatComparison(before[path], current[path]):
                result[path] = Changes(Change.modified, stat_differences)
            elif include_unchanged:
                result[path] = Changes(Change.unchanged, None)

        elif path in before:
            # left side only
            result[path] = Changes(Change.removed, None)

        else:
            # right side only
            result[path] = Changes(Change.added, None)

    return result


def render(items: StatusMap) -> str:
    """Render a mapping of Path to human-readable information about its Changes, one line per Path."""
    return "\n".join(
        f"{record.change + ':':{_CHANGE_COLUMN_WIDTH}}{location!s}{' ' + repr(record.details) if record.details is not None else ''}"
        for location, record in sorted(items.items())
    )


@contextmanager
def changes(path: Path) -> Generator[StatusMap]:
    """
    Record a directory tree twice, producing a mapping of changes made to all contents during the context manager.

    Caller may use func::render to print the changes.
    """
    a = record(path)
    status: StatusMap = {}

    try:
        yield status

    finally:
        b = record(path)

        status.update(compare(a, b))
