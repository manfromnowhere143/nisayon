# Which torque reached the simulated G1?

A command stays in the control array for 20 ms. A joint drive can
disappear for part of that time. The [experiment and results](../../../docs/experiments/results/g1-latch-2026-12-14/README.md)
follow the two records through a tray task, setdown, parking and inspection.

## Review without the simulator

Use the repository with uv and Python 3.12. The source changes postdate
the 0.2.0 tag. Keep the pinned parent packets under
[actuator-receipt-2026-12-14](../../../docs/experiments/results/actuator-receipt-2026-12-14/README.md).

```sh
uv run --frozen python -m examples.qualification.g1_latch.review
uv run --frozen python -m examples.qualification.g1_latch.measurement
```

The [reader](review.py) checks the four archive pins, source identities,
assignment order, common prefix, timing, held commands, measured drive,
predicates and comparisons. Use `--full` for the four reconstructed
reports. The default summary compares installed repeats with the
originals, including changes in retry cost. Exit 0 means the review
ran, 1 indicates invalid evidence and 2 denotes a usage or file error.
See the task outcome and confirmation fields for the scientific result.
The second command needs no trial data. It exhausts the discrete
observation schedules with and without trusted endpoints.

## Ask whether an incomplete record decides the task

```python
from nisayon.engine.actuation import review_actuation

# 220 g, interval 333, exact loss count and first two index sums.
labels = {(1, 2, 5, 6, 7): "rejected", (1, 3, 4, 5, 8): "supported"}
observed = [None] * 10
observed[2] = False
args = dict(moments=(5, 21, 115), outcomes=labels)
assert review_actuation(observed, **args).outcome == "supported"
assert review_actuation(observed, max_sample_errors=1, **args).outcome == "unresolved"
observed[3], observed[6] = False, True
assert review_actuation(observed, max_sample_errors=1, **args).outcome == "rejected"
```

Each index is one equal step. True means loss, False means powered
and None means unobserved. The first call assumes error-free readings.
The next two allow one wrong reading among all nonmissing bits. The
last call has two readings consistent with the fall and one with its
alternative. Each supplied moment must be exact. Mark unavailable sums
with None. The function accepts one to ten steps. It reports possible
histories and missing labels. Contradiction raises `ValueError`.

These labels apply only to the two recorded interventions at the
specified reset, interval and numerical resolution. Changing any of
those can change the outcome. Supply labels only after checking their
scope. The low-level function cannot authenticate a caller's table.
Unknown effects, a shared clock fault or erroneous aggregate counters
need a different measurement model.

## Acquire new simulations

The native route uses the existing [locked environment](../../../experiments/ricci_numerics04/native/uv.lock).
The first call may fetch the [pinned model](../../../experiments/ricci_brain01/reference.json).
The [Unitree G1 license](../../../experiments/ricci_brain01/UNITREE_G1_LICENSE.txt)
applies. No robot connection is used. From the repository root run

```sh
(cd experiments/ricci_numerics04/native && uv sync --frozen --no-dev --python 3.12)
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$PWD:$PWD/src:$PWD/experiments/ricci_brain01"
PY="$PWD/experiments/ricci_numerics04/native/.venv/bin/python"
LAB=examples.qualification.g1_latch
OUT="$(mktemp -d)"
"$PY" -m "$LAB.run" retry "$OUT/retry"
"$PY" -m "$LAB.review" --export "$OUT/retry" "$OUT/retry.nisayon.zip" > "$OUT/receipt.json"
PIN="$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["sha256"])' "$OUT/receipt.json")"
"$PY" -m "$LAB.review" --archive "$OUT/retry.nisayon.zip" --sha256 "$PIN"
```

Use a distinct folder for each of the other three frames.

```sh
"$PY" -m "$LAB.run" recovery "$OUT/recovery"
"$PY" -m "$LAB.challenge" "$OUT/neighbors"
"$PY" -m "$LAB.resolution" "$OUT/resolution"
```

Export and review each folder with its own path and pin. Retain
each receipt separately. Acquisition writes a new folder and a start
record per assignment. An interrupted attempt stays in its folder.
The exporter refuses incomplete evidence. Investigate a failed
attempt before starting a new frame. A fresh simulation of these
exposed conditions does not open a held-out confirmation set.
