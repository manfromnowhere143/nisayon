# Qualify successive feedback changes

A controller can get closer to the target on every trial and silently spend the
same speed allowance twice. This developer preview executes a specific
closed-loop task on the [existing MuJoCo slider](../../../src/nisayon/lab/contact.py).
It preserves a fixed rule across a bounded series of proposals.
[Read the outcome and full costs](../../../docs/experiments/results/succession-2026-12-13/README.md).

## Recompute the saved study

From this revision, with Python 3.12.13 and uv 0.11.28, run

```sh
uv run --frozen python examples/qualification/succession/review.py
```

The review uses neither MuJoCo nor the controller. It verifies a separately
pinned index, reads each observation, recomputes action consistency, task and
protection, and checks the accepted lineage. It also repeats the conventional
calculation. Successful review can include rejections. All assignments count.

For a stronger local comparison with the declared simulator, run

```sh
uv run --frozen --group native python examples/qualification/succession/replay_physics.py
```

This optional check solves the pinned model from reset using the recorded
commands, compares the available outputs exactly and reports whether selected
binary hashes match. It leaves missing values unknown. A difference across
machines requires investigation. It cannot change a historical decision.

## Execute on CPU

Install the locked native profile. Choose new output directories for each run.

```sh
uv sync --frozen --group native
uv run --frozen --group native python examples/qualification/succession/run.py --output artifacts/slider-smoke
```

This executes a baseline, one proposal and a final confirmation. To run four
matched arms plus a separate succession with an intentionally killed local
worker, use

```sh
uv run --frozen --group native python examples/qualification/succession/run.py --study --output artifacts/slider-study
```

Keep the printed index digest outside the output folder. To recheck your own
run, pass the directory and the recorded value as `--sha256` to `review.py`.
The demonstration velocities are public. Repeating them executes new physics
on exposed conditions. It supplies no independent sample. The root contract
uses local Unix file locking and a fixed MuJoCo 3.3.2 model with NumPy 1.26.4.
Use the ordinary software SDK for software verdicts. No version tag changed.

## Use the library

The following example uses a separate local directory. Supply a complete list
of known velocities for your experiment, including any prior practice. The
numbers here demonstrate API usage and are already public.

```python
from pathlib import Path
from nisayon.engine import succession
from nisayon.engine.succession_review import review_campaign

store = succession.CampaignSession(Path("example-slider"))
root = {"kp": 120, "kd": 10, "hold_ms": 1}
candidate = {"kp": 140, "kd": 10, "hold_ms": 1}
report = succession.create_campaign(
    store,
    root,
    panels=[[-21, 121], [-11, 111], [-1, 101]],
    known_mm_s=[-100, 50, 200],
)
for artifact in (root, candidate, None):
    token = succession.enroll(
        store,
        report["accepted"] if artifact is None else artifact,
        expected_checkpoint=report["checkpoint"],
        expected_parent=report["head"],
    )
    report = succession.resume(store, token)
    print(report["stages"][-1]["status"], report["accepted"])

pin = report["checkpoint"]
succession.export_campaign(store, "slider.nisayon.zip", expected_checkpoint=pin)
reviewed = review_campaign("slider.nisayon.zip", expected_checkpoint=pin)
print(reviewed["confirmation"])
```

Retain the enrollment and latest checkpoint after each operation. To pause at
a completed trial boundary use `resume(store, token, max_trials=1)`. After a
process death use `inspect_campaign(store, since=pin)` with an earlier trusted
tip. Inspect `active`, then call `resume(store, token, since=pin)` for that same
enrollment. An exact retry returns the existing identity. A competing writer
must submit against the current head and checkpoint. An active stage blocks new
submissions. A pending start becomes interrupted when the writer regains the lock.
One retry starts from a complete reset on that same assignment. A second loss
leaves an unknown. A bad return spends its assignment even when the next
call would succeed. No trajectory is spliced.

The [writer](../../../src/nisayon/engine/succession.py) reuses declaration
attempts, exclusive durable writes and condition reservations. One immutable
receipt chain contains the complete reservation map and all committed starts,
results and decisions. Its promotion receipt is the only accepted-state update.
Operational invocation logs remain in the local store. Export includes every
enrolled trial attempt and omits queue and rejected API-call diagnostics.
A partial prefix can be reviewed but cannot supply the missing decision.
A failed initial reservation has no admitted baseline. Preserve the failed
directory and its spent conditions. Never reuse its directory as a fresh store.

## Reuse a verified history

Keep the same `CampaignSession` for each call on a single local store.
Passing a plain directory replays the history on every open. The session
compares every earlier receipt byte for byte. It rechecks the contract,
applies the evaluator to new records and returns an isolated report.
Discarding the handle or restarting costs a full replay. The store and
archive format are unchanged.

Always keep the latest checkpoint separately. Passing `since` requires
ancestry. Enrollment checks the current checkpoint and accepted parent,
with exact historical retries returning the recorded identity. Export
and portable review require the exact checkpoint. These distinctions
matter when [two histories end on the same controller](../../../docs/experiments/results/verified-prefix-2026-12-14/README.md#two-valid-endings).

The contract includes the writer source. Historical archives remain readable
and old stores can be inspected and exported. Continue an existing store
with the exact writer and native environment that created it. Start a new
store for a new source revision. Repeating a published reset is development
work even when the store itself has never seen it.

Recompute the [session measurements](../../../docs/experiments/results/verified-prefix-2026-12-14/README.md)
from a checkout without a simulator.

```sh
uv run --frozen python examples/qualification/succession/review_prefix.py
```

## Exact scope

- The first and last panels are baseline restoration and final confirmation.
  Between them submit full configurations. The fixed horizon is three to twelve
  panels, one to four new velocities each, at most 32 across panels, and one
  repeated 50 mm/s sentinel in every panel. Each velocity is an integer from
  −250 to 250 mm/s. Panel conditions cannot repeat or overlap declared history.
  The registry covers this store only. Paired roles share a reset by design.
- Each stage executes root, parent and candidate. All three roles must finish
  within 10 mm of 100 mm after 500 steps and move at most 1 mm/s at the end.
  Peak overshoot may be at most 5 mm. Peak absolute speed may increase by at
  most 140 mm/s above the root on that same condition. Every proposal must
  reduce absolute terminal error by at least 250 µm relative to its actual
  parent **on every condition**. Threshold comparisons use exact ratios of the
  reported binary64 metrics. The root and protected set never migrate.
- Only verified support advances the baseline or proposal. A candidate failure
  rejects it. Incomplete measurements or a lost reference withhold a decision.
  Invalid observations block promotion. Final confirmation repeats the accepted
  artifact against its actual predecessor and the root on a reserved panel.
  Its verdict is distinct from the historical head. Inspect both.
- [Native capture](../../../src/nisayon/engine/slider_native.py) uses a new model,
  controller and data for every trial. After 200 settling steps it resets time,
  travel, horizontal velocity, normal velocity and warm start. A deterministic
  PD controller samples position and velocity, clips force to ±6 N and holds it
  between updates. No learned weights, random seed or external assets enter.
  Each recorded step contains successor x, velocity, command, applied force,
  acceleration and horizontal constraint force in SI units.
- The [reader](../../../src/nisayon/engine/succession_review.py) checks the initial
  integration vector, instrumented force, feedback timing, horizontal force
  balance and both Euler updates. The simulator, runtime declarations, time of
  observation and honest capture remain trusted. No arbitrary physics engine
  can be authenticated from a finite trajectory. A changed plant, protected
  scorer or source requires a new campaign. No old verdict or raw-data reuse
  path is enabled. A local hash chain needs complete enrollment and an external
  checkpoint to detect omissions. It cannot detect an entirely hidden history.

Read the [decision and prior methods](../../../docs/experiments/results/succession-2026-12-13/DECISION.md)
for the sampling boundary, development choices and reasons for the census.
