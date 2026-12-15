# Reproduce N124

Run from the repository root in a trusted checkout. Keep the historical
Brain 01 environment intact. Use the [existing lock](../ricci_numerics04/native/uv.lock)
that contains both OSQP 1.0.4 and PIQP 0.8.1.

## Read the published experiment

```sh
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
M=experiments.ricci_recovery
.venv/bin/python -m "$M.report"
.venv/bin/python -m "$M.figure"
```

The first command verifies enrollment, pinned source and record hashes,
job order, stage clocks, solver routes, acknowledgement, worker release,
controller memory, selection and delayed application. It checks the
retained objectives and solver gap arithmetic, and recomputes the task
outcomes. It withholds the decision pending native replay. The second
command independently checks the plot against the saved six cases.

## Recompute the numerical and physical comparisons

```sh
N=experiments/ricci_numerics04/native
uv sync --project "$N" --frozen --python 3.12
P="$PWD/$N/.venv/bin/python"
"$P" -c 'from ricci_brain.model import fetch_reference; fetch_reference()'
"$P" -m "$M.report" --replay
```

Keep the [Unitree license](../ricci_brain01/UNITREE_G1_LICENSE.txt) with
the reference assets. The execution environment is recorded in each
index. Use a fresh interpreter with no profile hook for the retrospective
capture. The numerical comparison replays the three earlier interrupted
simulations, checks their complete problems and repeats both the status
diagnosis and the frozen continuation. The replay command also runs the
controlled branches and all live histories, checking the native decisions
and physical outcomes against the records.

Replay supplies the recorded release calendar and readings at the budget
checks. It never supplies the previous observation sequence. It verifies
what the recorded timing allowed. It cannot recreate contention, measure
a new latency distribution or guarantee bitwise equality on a different
platform. A numerical or physical discrepancy stops verification.

## Check the exploratory branches

```sh
"$P" -m "$M.report" --followup
```

This repeats the [fixed delivery and single-loss branches](FOLLOWUP.md)
from reset, verifies their retained histories and also checks the
published clock probes. It withholds the main decision unless you
include `--replay`. To measure six new worker calls with stage holds,
run `"$P" -m "$M.edge" "$(mktemp -d)/edges.json"`. Host timing may
change the route. These probes stop before the receiver.

## Run new development trials

```sh
out="$(mktemp -d)"
"$P" -m "$M.problems" "$out/problems.json.gz"
"$P" -m "$M.screen" --save "$out/screen.json"
"$P" -m "$M.gap" "$out/gap.json"
"$P" -m "$M.develop" "$out/controlled"
"$P" -m "$M.panel" "$out/live"
```

The offline screen reads the published problems. To reconstruct
those problems again and compare against publication use `"$P" -m "$M.screen" --replay`.
The last command prints the digest of the new development index.
Substitute that digest for `INDEX` in the following command.

```sh
"$P" -m "$M.review" "$out/live" INDEX "$out/review.json" --replay
```

The [confirmation entry point](confirm.py) records a single historical
experiment. It excludes the draws known before N124. Any subsequent
confirmation must also exclude all eight newly published seeds and later
draws. Preserve every enrolled attempt, including any interruption.
The fixed histories, the five live development trials and the six
original numerical cases do not add to the confirmation sample.

## Verification scope

The first command below passed 327 Ricci and solver tests, including
the N124 deadline, state, numerical and trial tests. The second passed
258 selected engine, evidence and SDK tests in the separate base
environment. These counts describe software checks.

```sh
"$P" -m pytest --import-mode=importlib -o addopts='' -q \
  experiments/ricci_recovery experiments/ricci_numerics04/test_native_bridge.py \
  experiments/ricci_deadline experiments/ricci_state experiments/ricci_boundary \
  experiments/ricci_timing experiments/ricci_research \
  experiments/ricci_brain01/tests experiments/ricci_brain02/tests
PYTHONPATH=src .venv/bin/python -m pytest -o addopts='' -q \
  tests/test_predictive_sufficiency.py tests/instrumentation/test_engineering_register.py \
  tests/engine/test_{drive_observation,actuator_receipt,evidence_io,actuation}.py \
  tests/engine/test_{command_delivery,contact_reference,contact_transition,contact_packet}.py \
  tests/test_sdk_catalog.py
```

An initial standalone `screen --replay` reached its final comparison
without a readable import for the screen digest. [The reader](pins.py)
now exports the frozen digest from [confirm.py](confirm.py). The
corrected command passed with unchanged numerical and trial records.
