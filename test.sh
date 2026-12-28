#!/usr/bin/env bash

# One test run, with coverage.

# Can be called from pytest-watcher:
# uv --offline tool run pytest-watcher . -- -v

.venv/bin/coverage run -m pytest "$@"
SUCCESS=$?

.venv/bin/coverage xml  # produce coverage.xml always

if [ $SUCCESS -eq 0 ]; then
    # only display coverage info if tests passed
    .venv/bin/coverage report
fi
