# Can a correction reach the actuator in time?

A G1 can finish the tray task on a fixed clock even when an actual call
took longer than its slot. I keep the task and the 20 ms command edge
fixed. I change when the numerical solver intervenes and what the system
does when a computation runs late.

[Results](../../../docs/experiments/results/command-delivery-2026-12-14/README.md) ·
[Original decision](../../../docs/experiments/results/command-delivery-2026-12-14/DECISION.md) ·
[Six interruption schedules](../../../docs/experiments/results/command-delivery-2026-12-14/WINDOW.md) ·
[Pending input](../../../docs/experiments/results/command-delivery-2026-12-14/PENDING.md) ·
[Worker state](../../../docs/experiments/results/command-delivery-2026-12-14/MEMORY.md) ·
[Filter test](../../../docs/experiments/results/command-delivery-2026-12-14/OBSERVATION.md) ·
[Touchdown](../../../docs/experiments/results/command-delivery-2026-12-14/LANDING.md) ·
[Inertial prediction](../../../docs/experiments/results/command-delivery-2026-12-14/AUDIT.md)

## Check the retained evidence

Run from the repository root with Python 3.12 and uv. A default review
checks the study index, eight archives, internal records, earlier G1 trajectories
and the original comparisons. Add `--full` to display costs, individual misses and
numerical witnesses. The installed base environment suffices.

```sh
uv run --frozen python -m examples.qualification.command_delivery.review
```

The expected [study index](../../../docs/experiments/results/command-delivery-2026-12-14/index.json) SHA-256 is
`0f06ec1c4329705cd6f9af333da62a04a6ed82b5b2c56be8997c5c4388443ed8`.
Read `trials = 158`, `winner = null` and `confirmation = not_opened`
together. The summary orders each state comparison by worker state
first and solver starting point second. Earlier and updated refer to the
job whose output never reached the actuator.

Exit zero means review completed. The timing gate can still withhold
confirmation. Invalid evidence exits 1. An invocation or file error exits 2.
The reader imports no robot controller, NumPy, OSQP, PIQP or MuJoCo.
Keep the study index hash outside the producer's store. A new packet
requires its own pin. The tagged 0.2.0 package predates these additions.

The [installed comparison](../../../docs/experiments/results/command-delivery-2026-12-14/INSTALL.md#compare-all-sixteen-histories)
is separate from the original study. Its command checks 16 repeated
trajectories and prints the timing decision that changed.
The inertial review covers 16 interventions and 32 trials with the
same delays shifted by one release. Both options accept `--full`.

```sh
uv run --frozen python -m examples.qualification.command_delivery.review --installed
uv run --frozen python -m examples.qualification.command_delivery.review --inertial
```

## Use the command clocks

Both operations consume releases in order. Supply a measured or explicitly
modeled duration for a started job, and `None` for a fully missed release.
Each call returns the disposition and the next immutable state.
One worker serves a command at a time. An output marked `ready` still
needs to pass the deployment's own admission checks.

```python
from nisayon.engine.command_delivery import CommandClock, review_deliveries
from nisayon.engine.pending_delivery import PendingClock, review_pending

period = 20_000_000
late = 40_479_583
skip, keep = CommandClock(period), PendingClock(period)
for tick, duration in [(0, late), (1, None)]:
    a, skip = skip.advance(tick, duration)
    b, keep = keep.advance(tick, duration)
    assert a == b

assert not skip.available
assert keep.budget_ns == 19_520_417
assert keep.advance(2, keep.budget_ns)[0] == "ready"
assert keep.advance(2, keep.budget_ns + 1)[0] == "discard"

# The last field identifies the job actually issued, or a local fallback.
history = [(0, late, None), (1, None, None)]
assert review_deliveries(period, history + [(2, None, None)])[-1] == "busy"
assert review_pending(period, history + [(2, keep.budget_ns, 2)])[-1] == ("ready", 19_520_417)
```

The [skip clock](../../../src/nisayon/engine/command_delivery.py)
misses an occupied release. The [pending clock](../../../src/nisayon/engine/pending_delivery.py)
allows a delayed start on an unexpired sample. It has no backlog beyond
that input. Neither clock issues a command itself. Timers must share a
monotone time base. Durations here are exact integer nanoseconds at the
chosen software boundary. A physical deployment must also bound capture,
dispatch and transport uncertainty. An unknown relationship between
clocks cannot be resolved by passing in zero delay.

## Run an exposed native comparison

The [native lock](../../../experiments/ricci_numerics04/native/uv.lock)
binds the original controller dependencies plus the dense solver.
The robot model uses [pinned source assets](../../../experiments/ricci_brain01/reference.json)
and the [Unitree G1 license](../../../experiments/ricci_brain01/UNITREE_G1_LICENSE.txt).
First use downloads and verifies the model files if absent. No hardware
is contacted. Use a clean output location on each invocation.

```sh
(cd experiments/ricci_numerics04/native && uv sync --frozen --no-dev --python 3.12)
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$PWD:$PWD/src:$PWD/experiments/ricci_brain01"
PY="$PWD/experiments/ricci_numerics04/native/.venv/bin/python"
LAB=examples.qualification.command_delivery
OUT="$(mktemp -d)"
"$PY" -m "$LAB.run" smoke "$OUT/smoke"
```

The smoke case compares two policies on the exposed 220 g failure.
To export it, keep the printed SHA-256 with the separate reviewer.

```sh
PIN="$("$PY" -c 'from pathlib import Path; import sys; from examples.qualification.command_delivery.packet import export; root=Path(sys.argv[1]); print(export(root/"smoke", root/"smoke.nisayon.zip")["sha256"])' "$OUT")"
"$PY" -m "$LAB.review" --archive "$OUT/smoke.nisayon.zip" --sha256 "$PIN" --full
```

For the longer study run the following in the same shell, in sequence.

```sh
"$PY" -m "$LAB.run" fixed "$OUT/fixed"
"$PY" -m "$LAB.run" challenge "$OUT/challenge"
"$PY" -m "$LAB.run" measured "$OUT/measured"
"$PY" -m "$LAB.window" "$OUT/window"
"$PY" -m "$LAB.handover" "$OUT/handover"
"$PY" -m "$LAB.carry" "$OUT/carry"
"$PY" -m "$LAB.observation" "$OUT/observation"
"$PY" -m "$LAB.landing" "$OUT/landing"
```

The last five commands use the **published** schedules and historical
inputs. The window experiment requires the fixed archive. The next four
read the measured, handover, carry and observation archives, respectively,
including the earlier references each needs. Copy the required published
archives alongside any new separate export. Keep the originals intact. A run on another machine can have different timing,
numerical or task outcomes. A different native result needs its own study
identity and comparison. No invocation turns an exposed input into new
terminal evidence.

For the separate prediction experiment, use the same environment and
keep the published archives in place. The first driver uses the observation
histories. The second moves delays from the measured histories. Neither
uses the newly generated trajectories as a schedule.

```sh
"$PY" -m "$LAB.propagation" "$OUT/propagation"
"$PY" -m "$LAB.neighbors" "$OUT/neighbors"
```

## Boundaries of the experiment

* The [native port](native.py) reuses the pinned original policy and simulator
  with instance-local solver and acquisition bindings. The primary point,
  secondary point and unscaled constraint rows are retained on retries.
  The [reader](audit.py) checks row errors and recovers issued retry torques
  from the dynamics rows and their bounds. It trusts
  objective and warm-start capture, estimator and controller state, solver
  status, transducer capture and the native dynamics. It does not prove
  optimality.
* The supervisor supplies bounded continuation independently on a missed
  edge. Its latest admitted torque and refusal counter survive late
  computations. The numerical warm start and estimator remember work the
  worker performed. Only the explicit filter interventions process an
  otherwise skipped sample. The G1 keeps moving during unavailable
  command intervals. Three consecutive
  refusals end the simulation without a claim of safe stop.
* The [study reader](review.py) reconstructs issued command history, checks
  fixture release on the next interval, and uses the original [G1 predicates](../../../src/nisayon/engine/contact_rules.py)
  on the resulting trajectory. It compares the complete prefix through
  the interval before the first changed command can act. Timing measurements
  and recorded integration-state digests are capture premises.
* The [state reader](state_review.py) checks synchronized prefixes,
  both unchanged endpoints, the stored starting points, input ages,
  the support predicate and the release at which the anchor was latched.
  The sensor model, worker internals and the measured anchor coordinates
  remain capture premises. A match covers the recorded trajectory.
  The filter and landing tests compare processing time separately with
  the remaining interval. Excess time disqualifies a timing claim.
* Each output directory is create-only. A failure or lost process leaves a
  start and may leave a failure record. The reader refuses an incomplete
  study. The bounded comparison offers no mid-episode restart. Keep prior
  starts and charge a new execution separately.
* The same `.nisayon.zip` framing carries a plan, starts, costs, assessment
  and one lossless `.result.json.gz` member per acquisition. The reader
  bounds both archive and expanded bytes. Membership and expected pins
  cannot prove that no other experiment exists.
