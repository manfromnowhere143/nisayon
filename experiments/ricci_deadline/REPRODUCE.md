# Reproduce the two timing comparisons

Use a trusted checkout and run from the repository root. All inputs are
local except the original G1 assets for native replay. Keep the
[Unitree license](../ricci_brain01/UNITREE_G1_LICENSE.txt) with those assets.

## Read the archived runs

```sh
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
M=experiments.ricci_deadline
.venv/bin/python -m "$M.check"
.venv/bin/python -m "$M.terminal"
.venv/bin/python -m "$M.contrast"
.venv/bin/python -m "$M.constraints"
```

The [reader](check.py) verifies the pinned indices, enrollment order,
source bindings, measured histories, injected delays, acknowledgment
order, worker release, file counts and digests. It recomputes the
recorded costs and task verdicts. It withholds the selection decisions
until native replay. The next two commands report the earlier interruptions
and the retrospective nearest-duration comparison. The latter also
checks the published figure. Pass `--write` to intentionally rebuild it.
The final command checks the original candidates and the stored offline
witnesses against all saved rows using rational arithmetic.

## Recompute all trajectories

```sh
(cd experiments/ricci_brain01 && uv sync --frozen --python 3.12)
P="$PWD/experiments/ricci_brain01/.venv/bin/python"
"$P" -c 'from ricci_brain.model import fetch_reference; fetch_reference()'
"$P" -m "$M.check" --replay
"$P" -m pytest --import-mode=importlib -o addopts='' -q \
  experiments/ricci_deadline experiments/ricci_state experiments/ricci_boundary \
  experiments/ricci_timing experiments/ricci_research \
  experiments/ricci_brain01/tests experiments/ricci_brain02/tests
```

Replay uses each recorded calendar. It regenerates every observation
and started controller job, rechecks the selected command, applies it
one interval later and recomputes each trajectory. It verifies archive
contents and timing records separately. Replay does not recreate host
delays or remeasure the scheduling cost. Numerical equality may depend
on platform and locked package versions. The enrollment records include
their environment and source identities.

Native replay also checks the six [exploratory combinations](FOLLOWUP.md)
and recaptures all nine terminal constraint systems from the active solver.
Run in a fresh process without an existing profile hook. To repeat the
offline search independently, use a new output path. The original witnesses
remain pinned even if a different search returns another feasible point.

```sh
"$P" -m "$M.constraints" --save "$(mktemp -d)/rows.json.gz"
```

## Run a separate development comparison

```sh
out="$(mktemp -d)"
"$P" -m "$M.study" "$out/probes"
"$P" -m "$M.compare" "$out/sharing" --develop
```

Each command prints the digest of its index. Use the corresponding
digest as `PROBE_PIN` or `SHARING_PIN` for review.

```sh
"$P" -m "$M.review" "$out/probes" "$PROBE_PIN" --replay
"$P" -m "$M.compare" "$out/sharing" --sha256 "$SHARING_PIN" --replay
```

These commands reuse exposed resets. The original [confirmation
entry point](confirm.py) checks its historical development gate and
excludes the seeds known at that freeze. Any further confirmation
needs a new frozen enrollment excluding the six additional published
seeds and any other subsequent draws. Keep every interrupted enrollment.

## Targeted software checks

The combined Ricci command above passed 296 tests, including 31 for
N123. The separate Nisayon selection below passed 247 tests. These
counts measure software behavior. The six paired resets are the sample
for the scheduling comparison.

```sh
PYTHONPATH=src .venv/bin/python -m pytest -o addopts='' -q \
  tests/test_predictive_sufficiency.py tests/instrumentation/test_engineering_register.py \
  tests/engine/test_drive_observation.py tests/engine/test_actuator_receipt.py \
  tests/engine/test_evidence_io.py tests/engine/test_actuation.py \
  tests/engine/test_command_delivery.py tests/engine/test_contact_reference.py \
  tests/engine/test_contact_transition.py tests/engine/test_contact_packet.py
```
