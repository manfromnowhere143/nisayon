# Did the missed foot reading prevent the fall?

14 December 2026 · G1 simulation · [Original result](README.md) · [Plans](PROPAGATION.md) and [adjacent schedules](NEIGHBORS.md) · [Execution record](audit.json)

At release 175 the worker missed its deadline. At 176 it had time for
part of an estimate. The original comparison ended in a fall when the
controller only marked that packet seen. Running the contact filter
instead led to a completed inspection.

**The filter could omit the foot correction at 176 and still finish.**
It could even use the preceding inertial reading to advance its estimate.
Moving the same delay one release in either direction eliminated the
difference in completion. Every arm then finished.

This is a finding about one update in a controller that already used
contact information. The supervisor still used the live joint velocities
for both temporary commands. The estimator kept its prior contact state,
and normal sensing resumed at the next job. The experiment gives no
reason to remove a sensor.

## Four ways to process the same packet

The [original filter](../../../../experiments/ricci_brain01/ricci_brain/estimator.py)
integrates inertial measurements before computing foot kinematics and
applying contact corrections. Without the intermediate update, the next
inertial sample covers 40 ms. With it, the filter takes two 20 ms steps.
I compared those choices on all four exposed histories with a partial
interval left. Every run started from reset. Each later sensor packet
came from a new simulation.

| At the skipped release | Completed on original schedules | Completed on adjacent schedules | Exact matches to full trajectories, original / adjacent | Extra solves, original / adjacent |
| --- | ---: | ---: | ---: | ---: |
| Mark the packet seen, leave the filter alone | 3/4 | 8/8 | 0/4 · 0/8 | 12 · 10 |
| Predict with the preceding gyro and specific force | 4/4 | 8/8 | 0/4 · 0/8 | 7 · 17 |
| Predict with the current gyro and specific force | 4/4 | 8/8 | 0/4 · 0/8 | 3 · 7 |
| Run the full contact filter | 4/4 | 8/8 | Reference | 4 · 7 |

The four timestamp controls and four full updates reproduced their
archived counterparts. For each shorter alternative, the first torque
difference from the full filter came two releases after the miss, on
the same sensor packet. The first different integration state followed
one interval later. At 175 the maximum differences at job 177 were
0.83843, 0.20647 and 0.24217 N·m in table order. The timestamp run
violated a joint limit at sample 468 and fell at 479.

I predicted that current inertial propagation would preserve completion
at 175. It did. The held reading also sufficed. I then predicted the
timestamp control would still lose at 174 and 176. **Both predictions
of a loss failed.** The adjacent schedules moved each measured miss by
one release while preserving its duration. All 32 trials completed.
Even on these ties, the held alternative required 17 extra solves
compared with seven for the full filter. A cheaper update can change
later work.

The two partial updates change the integration interval and the covariance
prediction together. Their success cannot identify which of these changes
mattered. These schedules share histories, include a deliberately selected
failure and have no sampling model. I used no new terminal conditions.

## What would happen to the next release?

All of these trajectories used an imposed schedule. I measured the
extra operation separately, including packet validation, input choice
and the local transfer out of the filter. This table includes the three
tightest schedules, each with **655,667 ns** left.

| Miss | Mark seen, ns | Preceding IMU, ns | Current IMU, ns | Full filter, ns |
| ---: | ---: | ---: | ---: | ---: |
| 174 | 8,875 | 111,792 | 124,083 | 811,459 |
| 175 | 7,584 | 94,917 | 181,459 | 934,709 |
| 176 | 6,625 | 115,209 | 99,167 | 891,542 |

Both partial updates fit all 12 sampled intervals. The full filter
exceeded three. Separately, 17 whole policy calls exceeded 20 ms across
the 48 runs, including five on the current-inertial arm and four on
the held arm. These are individual measurements on one development
machine. None qualifies a controller.

For a free worker starting the late job at release k, let P be the
period and D its duration, with P < D < 2P. The job and the skipped
release k+1 consume two consecutive refusals. The time available for
other work before k+2 is A = 2P − D. A nonpreemptive update of duration
U on that worker leaves a wait of W = max(0, U − A) at k+2. Assume it
starts as soon as the late job finishes, the supervisor is independently
available, the trial reaches that edge and no other overhead intervenes.

* With strict skip, W > 0 means the next release is lost. This forces a
  third refusal. Equality U = A still allows a job to start.
* With one pending input the next job has max(0, P − W) time left.
  A positive interval is only an opportunity. The job must still meet
  its edge and pass the numerical and supervisory tests.

In the [installed repeat](INSTALL.md), D was 39,344,333 ns and U was
800,208 ns. Charging that work leaves W = 144,541 ns. Strict skip
would expire. One pending input would have 19,855,459 ns left.
This calculation predicts availability only. I have no measured
trajectory for that alternative schedule. I do not reuse the recorded
future as evidence of a successful handoff.

## What the reviewer can check

Run from the repository root. Add `--full` for every case.

```sh
uv run --frozen python -m examples.qualification.command_delivery.review --installed
uv run --frozen python -m examples.qualification.command_delivery.review --inertial
uv run --frozen pytest -s tests/engine/test_command_delivery.py -k exact_retry_witnesses
```

The first command checks all 16 installed repeats. The second checks
[16 matched trials](propagation.nisayon.zip) and [32 adjacent trials](neighbors.nisayon.zip)
against the earlier archives. The [reader](../../../../examples/qualification/command_delivery/propagation_review.py)
binds both inertial vectors to the original packet representations.
It verifies the matched prefixes, prior solver point, supervisor state,
acquisition times and contact memory. For each partial update it
recomputes position, velocity and orientation using scalar arithmetic
and Rodrigues' formula to 10⁻¹² absolute component error. It checks that
the covariance fingerprint changed. It cannot reconstruct the covariance
from its hash, validate sensor calibration or prove the producer ran
the stated computation.

### Six inconsistent records passed the earlier review

I rebuilt the member hashes and outer pin on six copies, leaving each
saved assessment intact. The reader at `966f428a` accepted all six.
The [new checks](../../../../tests/engine/test_command_delivery.py) reject
every copy. The original externally pinned evidence stayed intact.

| Changed in the copy | Evidence that rules it out |
| --- | --- |
| Shifted both torque bounds for one joint by 1 N·m | Returned point, torque row and actual issued command |
| Removed one friction coefficient | Assigned cone slope and force-row layout |
| Changed packet age from 24 to 21 ms | Fixed 2 ms sampling, 4 ms latency, zero dropout and 20 ms command period |
| Changed a sensor digest after the controlled prefix | Complete trajectory of the matching endpoint |
| Changed the prior and selected solver points together | Common pre-intervention points across the four arms |
| Changed a force by 0.5 N without crossing its threshold | Matched contact readings in the two landing arms |

In the [controller](../../../../experiments/ricci_brain01/ricci_brain/control.py)
each actuated dynamics row a has bounds l = −L − b and u = L − b.
L is the joint limit and b the bias. The torque at point x is therefore
a·x − (l + u)/2 before clipping. The [reviewer](../../../../examples/qualification/command_delivery/audit.py)
checks u − l against 2L, reconstructs torque using
[extended-precision products and sums](https://docs.python.org/3.12/library/math.html#math.sumprod)
and compares the clipped result to the issued command within 10⁻¹⁰ N·m.
For a discarded retry it checks the temporary command instead.
The tolerance addresses summation order in these captures. The original
controller's status and row limits still apply. Agreement within a numeric
tolerance cannot excuse crossing a decision threshold.

The third command checks both points using exact rational arithmetic on
the decoded binary64 inputs. It uses L − u to recover the bias separately.
Across the 158 original trials, 16 installed repeats and 48 new trials,
it evaluated 28,708 constraint rows at two points each, giving **57,416
row checks** in 260 retry records. The smallest normalized
primary violation was 1.04749 against a limit of one. The largest
secondary violation was 3.80 × 10⁻⁷. Of the 260 retries, 253 were issued.
The largest discrepancy in the 7,337 issued joint torques was
2.47 × 10⁻¹⁴ N·m. Repeated inputs are counted each time they occurred.
Only retries retain both numerical points. The objective, solver status,
ordinary solutions and physical model remain capture assumptions.

### Rechecking the earlier result

The [two-trial smoke run](audit.json) repeated the original stop at
333 intervals and the last-chance retry at job 332. I compared both
runs with fixed trials 10 and 9 respectively. Commands, sensors,
integration states and task samples matched. Run bindings and measured
costs differed. I checked all 1,281 points in the [pelvis plot](observation.svg)
against the two archived series to within 0.005 pixels.

For the eight original archives I checked the recorded trial costs,
counts, outcomes and durations against the [run record](runs.json).
Across all twelve archives I compared 112 individual file digests
with the files at their recorded acquisition revisions. These include
the command clocks, drivers and numerical adapter. The simulator and
controller have separate native bindings. I also rebuilt both earlier
reports and both new comparisons outside the checkout, using the wheel
and reader files without simulator or solver packages. Each matched
the corresponding checkout report byte for byte.

## Decision and cost

[Hartley et al.](https://arxiv.org/pdf/1904.09251v2) and
[Dellaert et al.](https://arxiv.org/pdf/2605.23100v1) motivate separating
inertial propagation and contact updates. Changing the entire estimator
to a smoother would lose the controlled common history. The
[independent legged QP benchmark](https://arxiv.org/pdf/2510.21773v3)
compares solver accuracy and cost under different structures. Here the
question is whether a point produced the recorded action. A solver ranking
cannot answer it. I kept the [existing solver comparison](../../../../experiments/ricci_numerics04/RESULTS.md)
and required the extra action check offline. I make no optimality claim.

The [skip and queue literature](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2020.21)
and [adaptive overrun proposal](https://arxiv.org/abs/2610.18361v1) give
other policies to test. Their models do not supply a measured execution
path for this controller. All 48 trials used the same pinned G1 stack on
an Apple M1 Pro. The two invocations took 111.297 and 237.780 s for
12,479 and 25,600 intervals. Trial CPU times were 106.666 and 225.572 s.
The [record](audit.json) retains nested costs and all slow calls. Setup,
task, withdrawal and inspection are included. These are local development
times with other work on the host. The 32-run job overlapped the native
test suite near the end.

The [original timing gate](DECISION.md) stays closed. Compare strict
skip, one pending input and a bounded update under common workload traces
on the intended runtime. Measure acquisition, dispatch, supervisor
availability, output handoff and all lost releases on a justified clock.
Preserve the fall and both neighboring ties. The physical pad study has
its own measurement requirements.
