#!/bin/bash
# From a full public Git clone, use only archived development outcomes.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
study=50a976060e87986b352f4921fe8c128e9841ba86
paper=docs/reviews/verification-2026-12-15
code=experiments/fixed_weight
pin=4d16a972811d03780919a97c98790850a7cd0dea
git diff --exit-code "$study" -- src/nisayon pyproject.toml uv.lock "$code/capture.py" "$code/references.py" "$code/references.txt"
git diff --exit-code HEAD -- "$paper" "$code"
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR="$d/plots"
UV_PROJECT_ENVIRONMENT="$d/study" uv sync --frozen --no-editable --no-dev --python 3.12 --extra simulation
python_study="$d/study/bin/python"
"$python_study" -I "$code/requirements.py"
"$python_study" -I -m nisayon.verification replicate "$paper"
"$python_study" -I -m nisayon.verification mutate "$paper" > "$d/mutations.jsonl"
test "$(wc -l < "$d/mutations.jsonl" | tr -d ' ')" = 68
"$python_study" -I "$code/review.py"
"$python_study" -I "$code/diagnose.py"
"$python_study" -I "$code/crosscheck.py" > "$d/arithmetic.json"
cmp "$paper/crosscheck.json" "$d/arithmetic.json"
# AnyRank has its own dependencies. Retrieve just the pinned package sources.
git_source=${NISAYON_ANYRANK_GIT:-}
if [ -z "$git_source" ]; then
    git_source="$d/upstream"
    git init -q "$git_source"
    git -C "$git_source" remote add origin https://github.com/irom-princeton/AnyRank.git
    git -C "$git_source" fetch -q --no-tags --filter=blob:none --depth=1 origin "$pin"
fi
mkdir "$d/source"
git -C "$git_source" archive "$pin" -- README.md pyproject.toml src | tar -x -C "$d/source"
uv venv --python 3.12 "$d/relative"
p="$d/relative/bin/python"
uv pip sync --python "$p" --require-hashes "$code/references.txt"
uv pip install --no-deps --python "$p" "$d/source"
"$p" -I "$code/references.py" > "$d/controls.json"
cmp "$paper/relative.json" "$d/controls.json"
echo 'Development evidence reproduced. Reserved evaluation remains closed.'
