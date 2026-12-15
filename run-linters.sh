#!/bin/bash -e

echo "Checking uv.lock is up to date..."
uv lock --check

echo "Formatting with ruff..."
uv run ruff format

echo "Linting with ruff..."
uv run ruff check --fix

echo "Type checking with basedpyright..."
uv run basedpyright