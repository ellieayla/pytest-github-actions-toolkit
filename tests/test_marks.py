from enum import IntFlag, auto

import pytest

from pytest_github_actions_toolkit.env import Name


class Expect(IntFlag):
    step_summary = auto()
    warning = auto()
    directory_tree = auto()


@pytest.mark.parametrize(
    ["expect", "testname"],
    [
        (Expect.step_summary, "test_mark_one_file"),
        (Expect.directory_tree, "test_mark_one_directory"),
        (Expect.step_summary | Expect.directory_tree, "test_mark_all_files"),
        (Expect.warning, "test_mark_without_citing_resource_paths"),
        (0, "test_mark_nothing"),
    ],
)
@pytest.mark.filterwarnings("default")  # one of these cases will emit warnings, isolate from parent pyproject.toml
def test_mark_causes_reports(testname: str, expect: Expect, pytester: pytest.Pytester) -> None:

    pytester.copy_example("example_mark_print_output_content.py")

    # Every test will XFAIL with a backtrace, and overall exit status will be 0.
    result = pytester.runpytest("example_mark_print_output_content.py", "--xfail-tb", "-k", testname)
    assert result.ret == 0

    # Each test will have failed, and maybe warned too
    result.assert_outcomes(xfailed=1, warnings=1 if (expect & Expect.warning) else 0)

    # But with different report sections
    captured_step_summary_pattern = f"*-- Captured*{Name.GITHUB_STEP_SUMMARY}*contents*teardown*"
    if expect & Expect.step_summary:
        result.stdout.fnmatch_lines(
            [
                captured_step_summary_pattern,
                "* 1 | words",
            ]
        )
    else:
        result.stdout.no_fnmatch_line(captured_step_summary_pattern)

    warning_mark_without_fixture_pattern = (
        "*Warning: Test marked with @pytest.mark.print_output_content doesn't use github_resource_paths. Remove the mark or add the fixture."
    )
    if expect & Expect.warning:
        result.stdout.fnmatch_lines(
            [
                warning_mark_without_fixture_pattern,
            ]
        )
    else:
        result.stdout.no_fnmatch_line(warning_mark_without_fixture_pattern)

    captured_runner_temp_pattern = "*Captured RUNNER_TEMP * contents at teardown*"
    if expect & Expect.directory_tree:
        result.stdout.fnmatch_lines(
            [
                captured_runner_temp_pattern,
                "└── *",
            ]
        )
    else:
        result.stdout.no_fnmatch_line(
            captured_runner_temp_pattern,
        )
