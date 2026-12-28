from collections.abc import Generator
from contextlib import contextmanager
from difflib import unified_diff
from pathlib import Path

import pytest

from .tree import tree


@contextmanager
def report_directory_changes(node: pytest.Function, location: Path, name: str | None = None, description: str = "teardown") -> Generator[Path]:
    """Report the directory content changes during the context manager, as a diff of asciiart."""
    directory_asciiart_before = list(tree(location, include_summary=True))

    yield location

    if name is None:
        name = location.name

    directory_asciiart_after = list(tree(location, include_summary=True))

    changes = "".join(
        unified_diff(
            a=directory_asciiart_before,
            b=directory_asciiart_after,
            fromfile=f"{name} contents before",
            tofile=f"{name} contents after",
            n=max(len(directory_asciiart_before), len(directory_asciiart_after)),
        )
    )

    node.add_report_section(description, f"{name} directory contents at", changes)
