# A more accurate controller exceeded the original speed allowance

13 December 2026 · [Reproduce or use the library](../../../../examples/qualification/succession/README.md) · [Design and prior work](DECISION.md) · [Study index](study/index.json)

The third proposal reduced terminal error from 1.918 to 0.574 mm at the
50 mm/s reset. It raised peak speed by 32.51 mm/s over the accepted parent.
**The same proposal raised peak speed by 153.47 mm/s over the original.**
The frozen allowance was 140 mm/s. A predecessor-only check would have
accepted all three comparisons for this proposal. The persistent check
rejected all three. Two earlier improvements remained admitted.

![On the 50 mm/s reset, final error falls from 6.629 to 3.384, 1.918 and 0.574 mm. Peak speed rises by 80.79, 120.96 and 153.47 mm/s. Only the third proposal exceeds the 140 mm/s allowance.](speed-allowance.svg)

The chart uses the 50 mm/s reset in the first four stages of the
[live run](study/live.json). Each bar measures the difference from the same
original peak of 694.89 mm/s. The dashed line marks the permitted increase.

For the fifth proposal I removed one terminal measurement. The engine
withheld admission even though the measured cases improved. A process death
in an earlier stage cost another attempt. Its retry began with a new reset
and retained the preceding trial. These are controlled failures in a CPU
simulation. I used a single contemporary computer, no hardware, no learned
controller and no externally owned deployment.

In a [separate sensitivity check](PANELS.md) I ran all six controllers on
the same 29 exposed resets. The first two changes passed every pairing.
The third failed all 378 pairings against the root and passed all 378 against
its parent. The fifth passed only 276. Rounding one measured gain before
comparison would have let 24 extra panels pass. The original missing
measurement remains unknown.

## Read the decisions

From this source revision, run

```sh
uv run --frozen python examples/qualification/succession/review.py
```

The [review program](../../../../examples/qualification/succession/review.py) checks
the index against `e7dfaa39660e379c30c5ffe03cf17e2de3bfd51ee59eb342d4400fb7f445ebfb`.
It compares the conventional calculation with the portable reader on the actual
trajectories. The [live ZIP](study/live.nisayon.zip) can also be reviewed
directly with `review_campaign` and external checkpoint
`15ebcc1e10006459ae1a809b9923aa067414cd451a40265bc3e498c27580276f`.
Trust in that checkpoint comes from retaining it separately. Custody,
unreported campaigns and deliberate fabrication of matching signals remain
outside the test.

| Live stage | Gains and hold in ms | New initial velocities, mm/s | Worst measured final error, mm | Disposition |
|---|---|---|---:|---|
| Baseline | 120 / 10, 1 | −97, 197 | 6.629 | Supported, three identical executions per reset |
| 1 | 140 / 10, 1 | −87, 187 | 3.384 | Supported |
| 2 | 150 / 10, 2 | −77, 177 | 1.924 | Supported after whole-trial recovery |
| 3 | 160 / 10, 2 | −67, 167 | 0.574 | Rejected on all three root speed checks |
| 4 | 180 / 5, 1 | −57, 157 | 0.393 | Rejected on speed and overshoot in all three cases |
| 5 | 152 / 10, 1 | −47, 147 | 1.662 of two measured | Unresolved, missing final position at −47 |
| Confirmation | 150 / 10, 2 | −37, 137 | 1.918 | Supported against the original and last admitted predecessor |

The 50 mm/s regression reset was included each time. Each row assigned nine
trials. I reran all three roles on each reset. Peak speed increases over the
parent in stage 3 were 32.51, 34.32 and 31.26 mm/s. Increases from the
original were 153.47, 151.31 and 153.19 mm/s. Stage 4 overshot by up to
22.89 mm against the 5 mm cap. All changes are constructed interventions
on a native model.

The [final panel](study/live.json) measured terminal errors of 6.629, 6.630
and 6.606 mm on the root, 3.384, 3.389 and 3.351 mm on the predecessor,
and 1.918, 1.906 and 1.886 mm on the admitted change. All met the 10 mm
endpoint requirement. The admitted controller also met the 1 mm/s rest,
5 mm overshoot, 140 mm/s peak increase and 0.25 mm improvement requirements
on every pair. This final verdict is separate from historical promotion.
The two new velocities were outside all fixed, harness and development
panels at execution. They were chosen deterministically and are now public.

## Fixed stream and separate live run

The [freeze](study/freeze.json) records dependency hashes, source identities,
rules, complete configurations, parent positions, masks and reset panels.
The reference, conventional script and SDK each acquired their own trajectories.
The reference executes all assignments. The conventional script additionally
checks the intended parent on entry and rolls back rejected changes. Both use
the same [conventional evaluator](../../../../examples/qualification/succession/reference.py).
The SDK executes an always-required check over its own fresh native observations,
inspects each result and verifies seven check exports. Its external caller owns
admission and lineage. The SDK still reports no automatic deployment acceptance.
The [durable campaign](study/fixed.nisayon.zip) binds the same sequence to
verified receipts and guarded enrollment. The conventional scripts lack its
transaction guarantees. They received the same decision and primitive review
obligations. None of the four encountered a worker loss.

All four fixed runs matched **every measured reading and trajectory digest**.
Each assigned 63 trials, completed 63 simulations and inspected all 63 records.
There were 62 complete measurement sets and one intentionally missing reading per
arm. Of five proposed changes, two were useful under the rule, two were harmful
and one lacked a complete reference. Each arm admitted both useful changes,
admitted neither harmful change and withheld the unknown. On the four decidable
proposals the comparison found zero false supports, zero false rejections and
zero missed opportunities in two eligible rounds. These are agreements with
the finite reference. The unavailable label stays outside those error counts.

The separate live run used the actual accepted parent and different new
conditions. I scheduled the same complete artifacts in advance. This tests
successive admission and recovery. It provides no estimate of a learning effect
or of independent transfer. The baseline, known sentinel and shared simulator
prevent counting these executions as independent samples from a population.

| Arm | Assigned / attempts | Visible outcomes | Setup ms | Declare ms | Reset ms | Final panel ms | Export ms | Review ms | Total wall s | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Full native](study/full.json) | 63 / 63 | 62 | 22 | 2.2 | 75.9 | 45 | 100 | 157 | 0.672 | 2.086 |
| [Conventional](study/conventional.json) | 63 / 63 | 62 | 14 | 2.3 | 61.8 | 45 | 90 | 161 | 0.585 | 0.578 |
| [Current SDK and caller](study/sdk.json) | 63 / 63 | 62 | 14 | 2.2 | 62.4 | 148 | 91 | 157 | 1.284 | 1.257 |
| [Persistent, fixed](study/fixed.json) | 63 / 63 | 62 | 18 | 1,040 | 70.7 | 941 | 615 | 306 | 4.893 | 4.787 |
| [Persistent, live](study/live.json) | 63 / 64 | 62 | 19 | 997 | 71.8 | 940 | 612 | 310 | 5.433 | 6.900 |

I display the total times to the nearest millisecond. The full rerun took
672,493,167 ns. I corrected its earlier display of 0.673 s to 0.672 s on
14 December without changing the recorded timings or any decision.

The live [worker marker](study/interruption.json) shows 125 post-reset steps
and 0.125 simulated seconds. The worker exited on signal 9. The frozen retry
used the same assigned reset. The lost start has unknown native duration.
Worker wall time including launch was 381 ms. Recovery including remaining
trials took 327 ms. Both are inside the live total. The totals include parent
and child CPU separately recorded, with process CPU sometimes exceeding wall
time. Reset, final panel, commit, acquisition and recovery overlap. Do not add
these columns. Reset times cover returned trials only.

Acquisition and primitive readback are different operations. The 315 assigned
trials produced 315 complete simulation horizons, one extra interrupted attempt
and 310 complete measurement sets. Every complete horizon cost 500 physics
steps after a 200-step reset. The driver also builds settled templates when
binding or checking the runtime. This overhead is included in wall time.
The fixed engine spent 2.913 s in execution and commit, including repeated
replay of earlier evidence. The conventional script spent 0.232 s in acquisition
and 0.085 s in scoring and local checks. The [execution](execution.json) took
13.133 s from the outer command. The inner study measured 12.992 s including
0.105 s of common intake. Setup of the cached development environment took
0.31 s separately. Machine load, first imports, fixed order and per-arm export
formats affect these single measurements. No fit or timing advantage follows.
I have no measured human engineering time, model cost, owner savings, energy
charge or amortization estimate. I reject the efficiency claim for this run.

## What the controls caught

At [ce813ed2](https://github.com/manfromnowhere143/nisayon/commit/ce813ed27f1c0a616fc929f0711604107f0e7c98),
a returned simulator warning left an open start that could be retried into
support. [Before](controls/unfixed.log) and [after](controls/fixed.log) show why
the writer must charge bad observations as observed. A second test changed
only the reported velocity of an earlier 50 mm/s trace. Saturated forces let
the first reader accept it for 200 mm/s. This [removed a rejection](controls/substitution-before.log).
The corrected [same control](controls/substitution-after.log) prevents that
admission by checking the first velocity increment and horizontal force
balance. [Source](controls/substitution.py.txt) and [tests](../../../../tests/engine/test_succession.py)
retain the counterexamples. Exact repeat consistency across the campaign
also prevents a changed deterministic sentinel from quietly becoming a parent.

The initial SDK harness used an unresolved temporary directory alias. After
resolving the path it reported missing code, runtime, population and scoring
dependencies. I declared each explicitly before the study and verified the
result with development inputs. Those setup attempts are separate from the
frozen counts. The locally captured SDK archives include host paths. I
retained their hashes, inspection outcomes and the [underlying observations](study/sdk.json.gz)
here. The portable [full](study/full.json.gz) and [conventional](study/conventional.json.gz)
inputs contain the same fields. Review of these files rechecks the trajectory
decisions. It does not regenerate the original SDK archive bytes.

## Challenge the measurements and the commit

I rebuilt the [declared plant](../../../../examples/qualification/succession/slider.xml)
from its pinned XML. The [second pass](../../../../examples/qualification/succession/replay_physics.py)
checks each assigned initial integration state after settling. It drives the
simulator from the recorded commands alone. No measured successor state feeds
back into this solve. Across 315 horizons, all **787,495 available outputs**
matched exactly on this machine. I compared position, velocity, actuator force,
acceleration and horizontal constraint force at each of 157,500 steps. The
five withheld positions stayed missing. The [receipt](verification/physics.json)
includes selected binary identities and 3.37 s for review and replay together.
This extra computation supplies no new terminal evidence. Exact numerical
agreement on another build or processor is untested.

To test what the algebra alone misses, I changed friction on the candidate
only in an [exploratory control](controls/friction.py.txt). I kept the
50 mm/s development reset and recorded the [entire sweep](controls/friction.json).
All 11 settings for gain 160 still failed at least one obligation. For gain
150 the error reduction fell from 1.466 mm at friction 0.30 to 0.059 mm at
0.35. That crosses the 0.25 mm requirement. Both traces satisfy the measured
force balance and integration equations. Replaying the declared 0.30 model
caught the latter mismatch at step one. These are single-condition probes,
outside the enrolled campaigns. The extra replay checks consistency with the
same simulator. It cannot establish physical truth or authenticate capture.

I also [killed a writer](controls/commit_boundary.py.txt) immediately before
and immediately after the exclusive link that publishes an admission. I
forked one disposable development prefix for these two probes. The first
retained the old parent until recovery. The second already exposed the new
parent with its decision. [Both](controls/commit_boundary.json) preserved all
12 trial results and ran zero additional trials on recovery and repeat.
This tests process interruption on the local filesystem. Power loss remains
untested.

To repeat the controls from the repository root, run

```sh
uv run --frozen --group native python examples/qualification/succession/replay_physics.py
PYTHONPATH=examples/qualification/succession uv run --frozen --group native python docs/experiments/results/succession-2026-12-13/controls/friction.py.txt
uv run --frozen --group native python docs/experiments/results/succession-2026-12-13/controls/commit_boundary.py.txt
```

## Revisions and verification

- [Protocol](https://github.com/manfromnowhere143/nisayon/commit/16401182467d6207d4a5687b6634fe03e804730d) preceded the new panels. [Capture](https://github.com/manfromnowhere143/nisayon/commit/933711217d5cda7efe1bd25406180251dd36d89a) used macOS 14.4 arm64, CPython 3.12.13, MuJoCo 3.3.2 and NumPy 1.26.4. The [lock](../../../../uv.lock) and [execution receipt](execution.json) identify the build and run boundary.
- The [clean wheel check](verification/portable.json) used a source build at `ef453708`. A second installation without MuJoCo, the controller or the campaign writer reviewed the [new smoke archive](verification/installed/smoke.nisayon.zip) and the captured live archive after moving the original run store. Both refused a wrong pin. The [existing command checks](verification/commands.json) retain the software verdict and transport distinctions. No release or hosted workflow was required.
- [Local validation](verification/gates.json) recorded 3,147 passes and 80 skips in `make check-base` and 264 passes with no skips in `make check-native`. Both include the same 39 campaign tests. The base checkout still had the native runtime. Optional tensor and simulation dependencies and one original local evidence store account for the skips. I checked the supplementary analyses separately. The project engineering inventory passes structural review. Component qualification remains incomplete. I ran no hosted jobs or frontend suite.
- The next experiment should hold admission and crash recovery obligations constant while comparing full prefix replay with a validated incremental implementation. Count all writes and revalidation work and preserve the same external-checkpoint attacks. A production value claim also needs a separately owned deployment and an untouched replication.
