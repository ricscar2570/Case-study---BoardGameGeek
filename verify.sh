#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export COVERAGE_FILE="$tmp/.coverage"
coverage run --source=catalog -m pytest -q
demo() { coverage run -a --source=catalog -m catalog "$tmp/test.db" "$@"; }
demo seed examples/agents.json
demo xml examples/games.xml 1
demo apply examples/update.json
demo peers 2 | grep -F 'Paper Moon'
coverage report -m --fail-under=95
python evaluate.py
python benchmark.py 1000000
python benchmark.py 10000000
