#!/bin/bash
# Only published development data and synthetic paths. No policy or reserve access.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
packet=docs/reviews/paired-2026-12-15
code=experiments/paired_inference
git diff --exit-code HEAD -- "$packet" "$code" tests/test_paired_inference.py
git diff --exit-code b69e2eccc2dd118993f0e3c3999cf98e7b5e34f4 -- src/nisayon pyproject.toml uv.lock docs/reviews/verification-2026-12-15
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export UV_PROJECT_ENVIRONMENT="$tmp/env" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
uv sync --no-editable --frozen --python 3.12 --extra simulation
runtime="$tmp/env/bin/python"
"$runtime" -I "$code/preflight.py" > "$tmp/preflight.json"
cmp "$packet/preflight.json" "$tmp/preflight.json"
"$runtime" -I -m pytest -ra --tb=short tests/test_paired_inference.py tests/test_fixed_weight_verification.py
"$runtime" -m experiments.paired_inference.report
