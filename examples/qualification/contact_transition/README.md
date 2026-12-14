# Qualify a contact change and the operation after setdown

The existing G1 task ends after the tray has been lifted, stepped forward
and released. I keep the simulation running. The robot must withdraw both
hands and bring them back to a prescribed inspection height. A new world
at the handover would erase the question.

[Read the result](../../../docs/experiments/results/contact-transition-2026-12-14/README.md) ·
[Review code](review.py) ·
[Writer](../../../src/nisayon/engine/contact_transition.py) ·
[Signal checks](../../../src/nisayon/engine/contact_rules.py) ·
[Archive reader](../../../src/nisayon/engine/contact_review.py)

For the two stopped trajectories, the [command study](../command_delivery/README.md)
checks whether a numerically acceptable correction arrived in time and
which controller updates survived a missed command. This packet keeps
the original confirmation decision.

## Review with the base environment

Run from the repository root. The first command needs only the base lock.
It reads eight retained archives, including the conventional scripts,
the interruption and the numerical diagnostics. Add `--full` for the
comparisons, costs and measurement witnesses.

```sh
uv run --frozen python -m examples.qualification.contact_transition.review

uv run --frozen python -m nisayon.engine.contact_review \
  docs/experiments/results/contact-transition-2026-12-14/live.nisayon.zip \
  --checkpoint d10b6a8e7252773156a7707f3671e8377b956ec9637c32cb30252d8588350a42
```

The second command also works with a wheel built from this source and
just the archive. Keep the checkpoint outside the producer's store.
Exit 0 reports a successful recomputation. Here the last scientific result
is `unresolved`. Exit 1 indicates invalid review evidence, including a wrong
pin. Exit 2 indicates an invocation or file problem. The original tagged
wheel predates these modules. The existing native software qualification
API and historical slider evaluator keep their original scope.

## Run the native path

Use Python 3.12, uv and a new, local output directory. The simulator has its
own lock. First setup downloads and checks the model files in the [Menagerie
manifest](../../../experiments/ricci_brain01/reference.json).
[Unitree license](../../../experiments/ricci_brain01/UNITREE_G1_LICENSE.txt).
There is no robot connection. Set the environment in a subshell or a
dedicated terminal.

```sh
(cd experiments/ricci_brain01 && uv sync --frozen --python 3.12)
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
PY="$PWD/experiments/ricci_brain01/.venv/bin/python"
LAB=examples.qualification.contact_transition
OUT="$(mktemp -d)"
"$PY" -m "$LAB.run" smoke "$OUT/smoke"
```

The smoke case establishes one baseline and screens a lift command on the
original material. The screen uses exact-input development reuse. It does
not promote a change. For the full screen and the separate live sequence,
run the following in the same shell.

```sh
"$PY" -m "$LAB.run" fixed "$OUT/fixed"
"$PY" -m "$LAB.run" live "$OUT/live" --screen "$OUT/fixed"
```

Each produces `store/`, `pin.json`, `campaign.nisayon.zip` and
`cost.json`. The enrollment order, live parent and verification result
determine what happens next. The final panel is already exposed to anyone
reading this record. Repeating these commands reproduces a development
experiment. It cannot create a new blind evaluation. Keep the new pins.

### Additional experiments

```sh
"$PY" -m "$LAB.ordinary" full "$OUT/full"
"$PY" -m "$LAB.ordinary" reuse "$OUT/reuse"
"$PY" -m "$LAB.service" "$OUT/station"
"$PY" -m "$LAB.service" "$OUT/transfer" --transfer
"$PY" -m "$LAB.service" "$OUT/challenge" --challenge
"$PY" -m "$LAB.diagnose" "$OUT/diagnose"
"$PY" -m "$LAB.refine" "$OUT/refine"
"$PY" -m "$LAB.deadline" "$OUT/deadline"
"$PY" -m "$LAB.interruption" "$OUT/interruption"
```

The final command deliberately kills its own child after 300 physics steps.
Run the diagnostics in separate processes. They instrument imported
functions within each process. The unchanged campaign adapter never enables
a diagnostic solver. The [ordinary comparison](comparison.py),
[station reader](service_review.py) and [guard reader](guard_review.py)
provide `export_scripts`, `export_service` and `export_guards` for separate
checks of a new study. Machine timing and solver outcomes can differ.
The study index in the repository applies only to its retained runs.

## Continue a stage from Python

This SDK path accepts the pinned adapter on the locked Python 3.12 profile.
The reader has no runtime dependency on that profile.

```python
from pathlib import Path
from examples.qualification.contact_transition import native
from examples.qualification.contact_transition.design import DEVELOPMENT, TERMINAL
from nisayon.engine import contact_transition as campaign
from nisayon.engine.contact_rules import ROOT

store = Path("g1-session")
state = campaign.create(store, native, development=DEVELOPMENT, terminal=TERMINAL)
state = campaign.enroll(
    store, "root", ROOT, expected_checkpoint=state["checkpoint"], expected_parent=None
)
state = campaign.resume(
    store,
    native,
    enrollment=state["enrollment"],
    expected_checkpoint=state["checkpoint"],
    max_trials=1,
)
checkpoint = state["checkpoint"]
state = campaign.inspect(store, expected_checkpoint=checkpoint)
state = campaign.resume(
    store, native, enrollment=state["enrollment"], expected_checkpoint=checkpoint
)
assert state["accepted_development"]
parent = state["accepted_development"]["receipt"]
candidate = dict(ROOT, mu_milli=500, cone_milli=350, lift_mm=70)
state = campaign.enroll(
    store, "change", candidate, expected_checkpoint=state["checkpoint"], expected_parent=parent
)
state = campaign.resume(
    store, native, enrollment=state["enrollment"], expected_checkpoint=state["checkpoint"]
)
pin = campaign.export(store, "development.nisayon.zip", expected_checkpoint=state["checkpoint"])
```

A `root` must pass all absolute requirements. A `screen` assesses an
alternative without changing the parent. A `change` reexecutes all four
cells and may advance development. A single `confirm` checks the current
head against its admitted predecessor and original baseline on the reserved
panel, then closes the campaign. The [driver](run.py) shows all four.
If the root fails there is no accepted parent. No operating authority follows
from development admission.

Use `inspect` after a worker loss to see the outstanding start and its
current checkpoint. Match the retained enrollment and use the current
checkpoint to resume. A lost worker consumes one attempt and permits one
fresh whole trial on the same assignment. A caught producer failure records
an invalid slot and reraises. A later resume completes the remaining slots.
No stage silently swaps its declaration, refunds an attempt or resumes from
a partial simulator snapshot. A stale writer gets a conflict.

The store is local to cooperating POSIX writers. It admits one to four
conditions in each of two disjoint panels, up to 24 stages and capacity
checks before enrollment. The adapter instantiates each trial anew. A
completed sample describes its own simulated world. Reuse preserves the
identity of that sample and cannot update the last observed state. A
modeled commissioning interruption can leave several possible installations.
A receipt cannot establish restoration, measurements during downtime,
a hidden history, or the physical installation of a controller.

## Check a station reference

```python
from nisayon.engine.contact_reference import dispatch_with_margin, choose

# Measured command intervals from the two original joint development resets.
served = {
    "18": [14756, 28718],
    "24": [20601, 34097],
    "30": [25974, 39726],
    "36": [31440, 45449],
    "42": [37003, 51241],
}
result = dispatch_with_margin(served, [18000, 42000], error_um=2000)
assert result["margin_half_um"] == 4117
assert choose(result["policy"], 27000) == "24"
```

The returned 4,117 half-micrometres mean a 2,058.5 µm allowance for
uniform inward movement of command limits. It is conditional on those
actions remaining available. An unobserved station can use a constant
command only if its interval covers every possible target. See the
[reference assumptions](../../../docs/experiments/results/contact-transition-2026-12-14/REFERENCE.md)
and the [follow-up test](../../../docs/experiments/results/contact-transition-2026-12-14/MARGIN.md).
