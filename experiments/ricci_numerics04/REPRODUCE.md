# Reproduce the numerical comparison

The public [corpus](../../reproduction/ricci_numerics04/problems.tar.gz) contains
all 1,692 captured QP instances, original row tolerances, original primal/dual
solutions and original warm starts. The [manifest](../../docs/experiments/results/ricci-numerics04-2026-12-04/corpus.json)
and [readback](../../docs/experiments/results/ricci-numerics04-2026-12-04/corpus-readback.json)
bind its 23,833,243 bytes and all 1,698 archive members. It contains simulated
development data; it contains no reserved confirmation answers or physical logs.

Run from the repository root with Python 3.12 and `uv`. These two profiles are
isolated from the historical Brain 01 environment. Do not synchronize or replace
that original environment to reproduce this study.

```sh
uv sync --frozen --project experiments/ricci_numerics04
uv sync --frozen --project experiments/ricci_numerics04/native
NISAYON_REPRO_ROOT="$(pwd)"
mkdir -p artifacts/numerics04-reproduce
mkdir artifacts/numerics04-reproduce/problems
tar -xzf reproduction/ricci_numerics04/problems.tar.gz \
  -C artifacts/numerics04-reproduce/problems

PYTHONPATH="$NISAYON_REPRO_ROOT:$NISAYON_REPRO_ROOT/src" \
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 \
experiments/ricci_numerics04/.venv/bin/python -m experiments.ricci_numerics04.benchmark \
  artifacts/numerics04-reproduce/problems/legacy \
  artifacts/numerics04-reproduce/problems/candidate \
  --out artifacts/numerics04-reproduce/current

PYTHONPATH="$NISAYON_REPRO_ROOT:$NISAYON_REPRO_ROOT/src" \
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 \
experiments/ricci_numerics04/native/.venv/bin/python -m experiments.ricci_numerics04.benchmark \
  artifacts/numerics04-reproduce/problems/legacy \
  artifacts/numerics04-reproduce/problems/candidate \
  --methods osqp_original_settings osqp_strict \
  --out artifacts/numerics04-reproduce/osqp-104

PYTHONPATH="$NISAYON_REPRO_ROOT:$NISAYON_REPRO_ROOT/src" \
experiments/ricci_numerics04/.venv/bin/python -m experiments.ricci_numerics04.audit \
  artifacts/numerics04-reproduce/current artifacts/numerics04-reproduce/osqp-104 \
  --out artifacts/numerics04-reproduce/audit.json

PYTHONPATH="$NISAYON_REPRO_ROOT:$NISAYON_REPRO_ROOT/src" \
experiments/ricci_numerics04/.venv/bin/python -m pytest -q experiments/ricci_numerics04
```

Outputs must be new paths; incomplete attempts remain available. The benchmark
copies its executing source before solving, verifies every input digest and
retains each primal/dual output. The separate audit checks every assignment,
repetition, solution digest and diagnostic. Solver errors remain in denominators.
Platform-dependent timing and numerical differences require analysis, not silent
replacement of the reference result.

The [compressed original trial streams](../../docs/experiments/results/ricci-numerics04-2026-12-04/README.md)
allow inspection of every original numerical result and cost. Individual original
solver witness files remain in the retained local store; running the commands
above generates new witnesses. The archive is sufficient to recompute the QP
comparison without the 68 original simulation trajectories.

## Native intervention

Full native replay additionally needs the exact retained phase source freeze,
reference assets and original native stores identified in the
[retention record](../../docs/experiments/results/ricci-numerics04-2026-12-04/retention.json).
The old and new stores, each approximately 3.51 GB, are retained locally and are not
embedded in Git. Compact published outcomes alone cannot reproduce a full native
manifest audit. The exact new protocols, source maps and control patches are in
the [native freeze](../../docs/experiments/results/ricci-numerics04-2026-12-04/native-freeze/freeze.json).

[prepare_native.py](prepare_native.py) refuses unless the complete numerical
gate passes, rechecks every captured solution and verifies all 1,692 controller
adapter outputs against it. The existing [bounded executor](../ricci_phase03/run_frozen.py)
runs the two new frozen producers from reset. [audit_native.py](audit_native.py)
checks the four cells against exact original anchors and recomputes task outcomes
and sampled-clock transitions. Inspect each command's `--help` for its explicit
source, manifest, output and interpreter arguments.

Current materialization separates the assignment template's creation time from
the new freeze's time. The executed materializer and unchanged original protocols
are retained with the [metadata correction](../../docs/experiments/results/ricci-numerics04-2026-12-04/native-metadata-note.json).
No reproduction command grants controller promotion or permission to operate a
physical robot.
