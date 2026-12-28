from pathlib import Path

import pytest

from pytest_github_actions_toolkit.dir_stat import changes, compare, record, render
from tests.test_tree import letter_directories


def test_tree_recording_compare(tmp_path: Path) -> None:
    """Make a directory tree, record its contents, make a change, record again, diff the recordings."""
    root = tmp_path / "empty"

    d = letter_directories()
    (root / d).mkdir(parents=True)

    a = record(root)

    (root / d.parent / "foo").write_text("foo")

    b = record(root)

    status = compare(a, b)

    diff = render(status)
    matcher = pytest.LineMatcher(sorted(diff.splitlines()))

    matcher.fnmatch_lines(
        [
            "added:     a/b/c/foo",
            "modified:  a/b/c *links*",
        ]
    )


def test_changes_contextmanager(tmp_path: Path) -> None:
    """Make a directory tree, make a change inside context manager, diff the recordings."""
    root = tmp_path / "empty"

    d = letter_directories()
    (root / d).mkdir(parents=True)

    with changes(root) as status:
        (root / d.parent / "foo").write_text("foo")

    diff = render(status)
    matcher = pytest.LineMatcher(sorted(diff.splitlines()))

    matcher.fnmatch_lines(
        [
            "added:     a/b/c/foo",
            "modified:  a/b/c *links*",
        ]
    )
