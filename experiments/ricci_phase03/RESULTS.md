# Explicit landing semantics expose a remaining numerical gate

**3 December 2026.** The candidate completes 19/34 exposed development cells;
legacy completes 14/34. Eight cells gain an observed completion and three lose
one. The candidate is rejected for promotion. Its aggregate gain does not remove
the nominal regression, other regressions, censoring or the need for fresh tests.

| Frozen stratum | Legacy completed | Candidate completed | Legacy / candidate censored |
| --- | ---: | ---: | ---: |
| Nominal reproduction | 8/8 | 7/8 | 0 / 1 |
| Exposed compound controls | 0/2 | 2/2 | 0 / 0 |
| Action/time factorial | 3/18 | 6/18 | 0 / 2 |
| Contact factorial | 3/6 | 4/6 | 3 / 2 |
| All declared cells | 14/34 | 19/34 | 3 / 5 |

These are fixed simulation cells, not independent samples from a deployment
population. No population confidence or hardware claim is made. Censored cases
remain unresolved beyond the retained prefix. All failures are retained.

The [prospective contract](CONTRACT.md) changes sampled phase/landing semantics
while retaining original sensors, estimator, QP, actuator limits, command
supervisor and task measurements. It clamps the predicted task phase at tick
299 until three consecutive supported updates confirm landing. Source copies
were frozen before execution; Brain 01 and RB-02 were not edited.

## What verification establishes

The [audit](../../work/research/edpi-predictive-2026-12-03/native-audit.json)
checks every file of all 68 new manifests, every recorded producer against the
prospective source freeze, complete input assignments, inherited outcome
recomputation and all 18,267 candidate clock updates. Its clock reference uses
the observed consecutive-support sequence and does not import the candidate
clock. It also validates the historical index against the repository anchor.
All 34 new legacy physical state arrays are bit-for-bit equal to RB-02.

Exact integer phase semantics do not imply exact equality to legacy floating
interpolation before landing. The first nominal command bit differences occur
at tick 100; the first differences above 0.1 Nm occur at tick 299. The experiment
tests the complete frozen clock intervention, not an isolated rounding error.

Lost completions are `nominal-00`, `compound-shared-000ms` and
`contact-m150-tc20-i40`. The first and third end as censored timeouts; the second
falls or drops. In `nominal-00`, the candidate stops at tick 322 after rejected
QP solutions. The last solver status is `solved`, but normalized constraint
residual is about 2.17248, exceeding the unchanged admission threshold of 1.
The supervisor correctly withholds qualification. Physical infeasibility does
not follow from this numerical rejection.

The compound control improves even with the `none` arm. Under legacy, `none`
and `candidate` have exactly equal torques. Under the clock candidate, their
largest issued/applied torque difference is only about 8.12e-8 Nm, below the
0.1 Nm reporting scale. The improved completion is not evidence that
the diagnostic action selector caused recovery.

## Costs and limits

The native command took 413.600816 s wall time. Nested campaign times are
189.297628 s and 223.312284 s; these overlap the outer command and must not be
added to it. Episodes simulated 332.3 s and 366.02 s respectively. Native stores
occupy about 3.51 GB, including per-episode model/source evidence. Analysis and
human review are additional costs; no complete-work savings claim is made.
Fourteen measured host policy deadline misses are retained. Simulation uses a
fixed modeled delivery delay and does not establish hardware real-time behavior.

The inherited evaluator is recomputed, not independently calibrated against
physical measurements. No GPU, physical robot or learned dynamics training was
used. Raw stores remain in the owning worktree's ignored `artifacts/` directory;
compact anchors and results are committed. Reproducing the native result requires
the pinned Brain 01 environment and reference assets.

The materializer, executor and auditor are research harnesses, not deployment
services. The executor refuses changed source/protocol hashes and an existing
output directory. A timeout or external interruption can leave partial output
without a per-arm receipt; use the outer `nisayon run` record to retain command
failure, and never treat a partial store as a completed comparison. The audit
requires both complete assignments. The completed campaign does not verify
recovery or resource limits for a deployed service.

## Reproduction

From the owning Nisayon worktree, using the existing locked Brain 01 interpreter:

```sh
PYTHONPATH=.:src python -m experiments.ricci_phase03.materialize \
  artifacts/ricci-phase03/frozen-new --assets /path/to/retained/unitree_g1
# Read freeze.json, review policy.patch, and hash the freeze before execution.
PYTHONPATH=.:src python -m experiments.ricci_phase03.run_frozen \
  artifacts/ricci-phase03/frozen-new --sha256 FREEZE_SHA256 \
  --out artifacts/ricci-phase03/native-new \
  --python /path/to/ricci_brain01/.venv/bin/python
PYTHONPATH=.:src:experiments/ricci_brain01 \
  /path/to/ricci_brain01/.venv/bin/python -m experiments.ricci_phase03.audit \
  artifacts/ricci-phase03/frozen-new --sha256 FREEZE_SHA256 \
  --native artifacts/ricci-phase03/native-new \
  --historical /path/to/retained/ricci-brain02/factorial-01 --out audit.json
```

This run's freeze SHA-256 is
`d900f67aede65b8416678e702a5afa2221b6a26625c1e9d4d12181872df05452`.
The [retention record](../../work/research/edpi-predictive-2026-12-03/retention.json)
locates source copies, protocols, receipts and native stores. Newly materialized
freezes include their creation time and consequently have their own digest.
