# Was there a command ready at the deadline?

15 December 2026 · N126 · Ricci Brain · G1 tray simulation · development evidence

**I held two replies past the deadline. Both runs finished inspection.**
In each case the driver had already calculated a fallback. If the driver
itself wakes late, that explanation can fail. Three earlier services
finished even though the driver started a required fallback past 20 ms.

[Inspect an interval](#inspect-an-interval) · [Check the clock](#what-the-clocks-say) ·
[Change the physics step](#does-the-landing-decision-survive-a-smaller-step) ·
[Reproduce the study](REPRODUCE.md)

![At job 325 the two held replies were validated after 22 ms. Both fallback calculations finished before half a millisecond.](receiver.svg)

## Why the worker can be late and the task can still finish

The [earlier warning comparison](../ricci_warning/README.md) stopped all
three attempts with the retained OSQP controller. I went back to its
11 records across N124 and N125. Five stopped after three consecutive
fallback selections. Of those final 15 opportunities, **seven jobs never
started**. Two expired in dispatch and five missed the driver's submission
window. Seven more had already crossed the deadline at the clock read
just before the first solver call. Only one still had time at that read.
[Each interrupted sequence](evidence/verification.json) retains its original
outcome. Faster optimization alone cannot reclaim the first 14 edges
if the earlier timestamps stay fixed.

The driver normally computes a backup from the last admitted torque and
the latest joint velocity. It subtracts 1.5 times velocity, subject to
the original torque limits. The backup can be ready before the worker
receives a job. Of those 15 final opportunities it was ready on ten,
late on four and uncertain on one.

The clock matters twice. A receiver can validate a worker result by
20 ms. The driver selects the command after that edge. The simulator
latches it on the next interval. The clock bounds below apply to
**availability for selection**. Physical transmission and motor response
are unmeasured.

## Inspect an interval

The [service API](reader.py) reads one complete history or its interrupted
prefix. It can cover all 800 releases through setdown, withdrawal and
inspection. The [original session API](../ricci_research/README.md)
continues to own its own stepping and branching contract. The reader has
no command authority. Run it in the source checkout with `PYTHONPATH=src`.

```python
from experiments.ricci_service import differences, read

held = read("N126", 0, sensors="attested")
sham = read("N126", 1, sensors="attested")
job = held.rows[325]
assert job.job.accepted and job.job.disposition == "deadline"
assert job.selection == "backup" and job.backup.eligible
assert job.issued_nm == held.rows[326].applied_nm
assert differences(held, sham)["sensor"] == 327

stop = read("N125", 8, sensors="attested")
assert stop.rows[375].backup.readiness == "unknown"
assert stop.rows[-1].next_latch_ns is None
```

The identity binds the study, trial, epoch, seed, recipe, initial state,
solver, feedback, memory, observer, source, transducers, asset manifest,
native environment and evaluator. Arm D in N122 clears solver memory.
Policy D in N124 and N125 runs PIQP throughout. Read those fields separately.

* The default `archive` view verifies the retained record and leaves
  sensor validity and acquisition times unknown. A digest cannot supply them.
* `attested` checks a pinned [native reconstruction](evidence/replay.json)
  or [N126 reconstruction](evidence/measured_replay.json) against the packet
  and every expanded sample stamp. The first interval has a seed command
  and no sample. Later samples came from substep 8 of the prior interval,
  4 ms before the simulated release. Changed validity or timing breaks
  the witness. The raw archived digests remain available.
* `replay` reruns the worker and physical simulation from reset against the
  recorded dispatch calendar. It checks the delivered sample, estimate,
  numerical path where present, receipt, selected and applied commands,
  drive, physics and terminal assessment. Replaying a schedule cannot
  measure a new deadline distribution.

For a [separate local acquisition](REPRODUCE.md#acquire-a-separate-timing-sample)
use `read_acquisition(folder, trial, index_sha256=pin)`. Supply the
digest emitted when that acquisition closed. Only `archive` and
`replay` are available for those packets. A new measurement cannot
inherit an earlier reconstruction.

Each interval separates dispatch, the guarded worker reply, receipt,
validation, feedback, treatment, worker availability, selected command,
previous command now applied and next latch if observed. The worker
reply is downstream of its guard. The drive digest covers simulated
actuator forces. A separate physical measurement field remains empty.
Host timestamps are monotonic nanoseconds. Simulation times have their
own zero. [First differences](evidence/shadow.json) compare the shared
prefix by event type and report unequal length separately. They make
no causal attribution across unmatched runs.

### A second decision alongside history

For a fallback available sometime in `[lo, hi]` and deadline `d`,
`hi ≤ d` establishes readiness and `lo > d` establishes lateness.
Otherwise readiness is unknown. Old records bound the computation
between latch and end of preparation. Six new services bracketed the
calculation directly. The [shadow rule](eligibility.py) also requires a
usable sensor source under the original age limit. No qualifying
candidate gives `no_qualified_command`. That verdict neither supplies a
stop command nor changes what the simulator applied.

An [invalid encoder test](evidence/encoder.json) changed only a placeholder
velocity from 0 to 1 rad/s while leaving its invalid flag set. The earlier
fallback changed first-joint torque by 1.5 N·m in the resumed session
and receiver calculation. The shadow rule reads no invalid velocity
and supplies no torque in either case. This synthetic fault did not
occur in the 99 histories.

## What the clocks say

The [91 historical records](evidence/replay.json) include 69 completions,
four rejected tasks and 18 unresolved attempts over 60,041 intervals.
Adding the eight development attempts gives the following
[assessment of required backups](evidence/shadow.json). Startup is
reported separately because the first sample has yet to arrive.

| Study | Services | Intervals | Backups after startup | Ready | Late | Unknown |
|---|---:|---:|---:|---:|---:|---:|
| [N122](../ricci_state/README.md) | 50 | 34,865 | 283 | 277 | 6 | 0 |
| [N124](../ricci_recovery/README.md) | 32 | 20,281 | 72 | 65 | 7 | 0 |
| [N125](../ricci_warning/README.md) | 9 | 4,895 | 19 | 15 | 3 | 1 |
| [N126](evidence/diagnostic.json) | 8 | 6,400 | 18 | 18 | 0 | 0 |
| Total | 99 | 66,441 | 392 | 375 | 16 | 1 |

**Three late backups belonged to completed services.** All were N122
arm D. The other 14 late or uncertain cases were in unresolved services.
Clearing still finished nine of ten tasks. Only six of those nine also
have evidence that every required post-startup backup was ready by
the edge. This extra check cannot tell us what an actuator would have
done in the other three, or whether clearing contributed to the delay.

| N122 trial and job | Driver woke | Preparation ended | Next simulated latch |
|---|---:|---:|---:|
| 08 · 557 | 21.031 ms | 21.229 ms | 28.350 ms |
| 11 · 557 | 20.990 ms | 21.189 ms | 28.267 ms |
| 38 · 774 | 25.082 ms | 25.306 ms | 31.063 ms |

### A measured loss on the retained controller

I froze the [plan](PLAN.md) at `1972e022e007` before acquisition.
Two sessions used the same exposed block 2 reset, each with a sham
and a forced wait for reply 325 until at least 22 ms. The second
session reversed the order. Both controls and both held services
finished all 800 intervals. Both held replies passed the worker guard,
missed validation and left the next job able to start. The first
changed selection, drive and observation were 325, 326 and 327 in
both pairs. Later numerical vetoes moved from 333 and 349 to 346 and
352. There were no missed starts or recorded task violations.

| Trial | Reply validated | Worker available | Driver selected | Next latch | Chosen |
|---|---:|---:|---:|---:|---|
| 00 | 22.238 ms | 22.624 ms | 20.023 ms | 20.105 ms | Fallback |
| 01 | 4.248 ms | 4.634 ms | 20.049 ms | 20.133 ms | Worker |
| 02 | 3.873 ms | 4.251 ms | 20.058 ms | 20.156 ms | Worker |
| 03 | 22.175 ms | 22.527 ms | 20.035 ms | 20.191 ms | Fallback |

All times are relative to release 325. Only the worker reply was held.
The driver and worker shared one Mac. These are two repeated pairs on
one reset, with two ties in task completion. The [full measurements](evidence/diagnostic.json)
include elapsed time, thread CPU, missed starts, vetoes and timing tails.

Two other sessions alternated fallback tracing off/on, then on/off.
All four completed with identical motion. In the first and second pair
respectively, tracing changed median preparation by +3.04 and −1.63 µs,
validation age by +21.48 and −10.75 µs, and availability by +18.94 and
−26.31 µs. The changes in maximum validation age were −4.31 and
+2.85 ms. This small comparison leaves the overhead uncertain.
The eight services used 137.75 s through worker drain and 20.47 s of
worker thread CPU inside controller calls. The [index](evidence/measured/index.json)
spans 165.79 s including gaps. Host idle before each start ranged from
80.81% to 89.33%. The host ran on battery and reported no warning.
There was no continuous thermal measurement or exclusive host reservation.

## Does the landing decision survive a smaller step?

The four measured services passed the development gate. I then ran
[72 controlled services](SCREEN.md) on three exposed resets. Every
branch starts from reset with fresh simulation of all subsequent motion
and samples. The calendar admits timely replies at 20 ms and delays the
specified reply to 22 ms. The control period, physical sensor schedule,
noise draws and evaluation cadence stay fixed as the integrator changes.

**Retained OSQP, A.** Across two friction values and four schedules,
A finished 24/24 at 2 ms and 23/24 at 1 ms. At each resolution 17 of
18 assigned losses changed a selection. One affected a reply the
controller had already vetoed. The single interruption was on block 7,
friction 0.60, loss of job 31. It ended before the landing decision.

**Full PIQP, D.** This rejected controller provides a diagnostic contrast.
T is the first usable estimated task phase at six seconds. Seat lowers
the anchored left foot target by 2 mm. Each entry lists unchanged,
Seat at T, then Seat one job later. A check means the service finished.
A cross means a fall.

| Exposed D case | 2 ms | 1 ms |
|---|---|---|
| Block 2, lost 325 | [× ✓ ×](evidence/screen/2-2D-1-600.json) | [× ✓ ×](evidence/screen/1-2D-1-600.json) |
| Block 5, lost 31 | [× ✓ ×](evidence/screen/2-5D-1-600.json) | [✓ ✓ ✓](evidence/screen/1-5D-1-600.json) |
| Block 7, timely | [× × ✓](evidence/screen/2-7D-0-600.json) | [× × ×](evidence/screen/1-7D-0-600.json) |
| Block 7, lost 31 | [× × ✓](evidence/screen/2-7D-1-600.json) | [× × ×](evidence/screen/1-7D-1-600.json) |

Both columns contain **four completions in twelve services**.
Only the block 2 repair survives as an incremental gain at both steps.
At 1 ms block 5 already finishes unaided and neither late block 7
correction works. The original live block 7 interruption stays unresolved.

### Why an immediate request could not change the interrupted A service

I selected the single interruption for [20 further runs](FOLLOWUP.md).
The missed reply changed selection at 31, drive at 32 and sensing at 33.
Immediate Seat was requested at 32. The landing anchor never became
available before stopping. The entire sensor, command, drive and
physics history matched the uncorrected run. A different warning time
cannot make this same target available earlier on the unchanged prefix.

| Plant step | A timely | A lost 31 | A lost 31 + immediate Seat | B timely | B lost 31 |
|---|---|---|---|---|---|
| [2 ms](evidence/resolution/2000.json) | Complete | Complete | Complete | Complete | Complete |
| [1 ms](evidence/resolution/1000.json) | Complete | Unresolved | Unresolved | Complete | Complete |
| [0.5 ms](evidence/resolution/500.json) | Complete | Complete | Complete | Complete | Complete |
| [0.25 ms](evidence/resolution/250.json) | Complete | Complete | Complete | Complete | Complete |

In that [1 ms run](evidence/resolution/1000.json), jobs 348–350 returned
OSQP status `solved` and unsuccessful polishing. The right ankle roll
acceleration fell below its braking bound by
0.001803, 0.003134 and 0.003010 rad/s² against a tolerance of
0.001 rad/s². Three consecutive vetoes
stopped the service. This is a numerical rejection sequence. It does
not prove infeasibility or a physical fall.

The existing [N124 continuation B](../ricci_recovery/NUMERICS.md)
first changed the trajectory at selection 330, well before the terminal
sequence. It still vetoed 354 after a second solve. It completed all
eight cases under the controlled calendar. The experiment did not charge
live delivery time for these solves. The reset was selected because of
the interruption. No independent task advantage follows.

## Decision

**Retain OSQP A. Stop developing a landing warning on this panel.**
The only incomplete A service had no usable landing target. The
continuation result depends on the physics step. Keep the numerical
tolerances, fallback, acknowledgement, N117 and hardware plans unchanged.

The [earlier outage comparison](../../docs/experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
kept the input driver available. The next experiment should separate
a late driver from a late worker. Compare inline preparation against a receiver with independent
access to the same timestamped encoder sample. Include a shared late
sample as a negative control. Require a qualified command by the edge
and complete service under measured cost. A second calculation that
depends on the same late input cannot recover that edge.

**16 December.** [The driver comparison](../ricci_receiver/README.md)
has now run. Direct access covered the imposed 22 ms driver delay on
all three resets. The receiver still depended on the common source.
The [complete task results](../ricci_receiver/availability.svg) kept
the change out of the default controller.

[Reproduction, costs and prior work](REPRODUCE.md) ·
[Source and evidence checks](verify.py) · [Machine-readable results](evidence/verification.json)
