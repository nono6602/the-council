#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ -x ".venv/bin/python" ]; then
  PYTHON=".venv/bin/python"
else
  PYTHON="python3"
fi

"$PYTHON" -m evaluation.smoke_test
"$PYTHON" -m evaluation.runner --mode self-check --output-dir evaluation/results
"$PYTHON" -m evaluation.analyzer \
  --input evaluation/results/self-check-runs.json \
  --output-json evaluation/results/self-check-analysis.json \
  --output-md evaluation/results/self-check-analysis.md
