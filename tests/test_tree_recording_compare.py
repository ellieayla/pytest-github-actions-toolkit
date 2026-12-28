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

    # add a file
    (root / d.parent / "foo").write_text("foo")
    # replace a directory with a file
    (root / d).rmdir()
    (root / d).write_text("directory d replaced with a file")

    b = record(root)

    status = compare(a, b)

    diff = render(status)
    matcher = pytest.LineMatcher(sorted(diff.splitlines()))

    matcher.fnmatch_lines(
        [
            "added:     a/b/c/foo",
            "modified:  a/b/c/d *type: dir => file*",
        ]
    )


def test_changes_contextmanager(tmp_path: Path) -> None:
    """Make a directory tree, make a change inside context manager, diff the recordings."""
    root = tmp_path / "empty"

    d = letter_directories()
    (root / d).mkdir(parents=True)

    with changes(root) as status:
        # add a file
        (root / d.parent / "foo").write_text("foo")
        # replace a directory with a file
        (root / d).rmdir()
        (root / d).write_text("directory d replaced with a file")

    diff = render(status)
    matcher = pytest.LineMatcher(sorted(diff.splitlines()))

    matcher.fnmatch_lines(
        [
            "added:     a/b/c/foo",
            "modified:  a/b/c/d *type: dir => file*",
        ]
    )
