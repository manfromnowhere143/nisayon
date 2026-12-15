# Which Ricci commands arrive in time to finish the job?

15 December 2026 · Local Python and MuJoCo experiment · G1 tray task

**Moving the same imposed wait from before a reply to after its
acknowledgment changed two stops into two completions.** The worker
was busy at the next release in both cases. Only one arrangement left
a usable command at the receiver.

One failure without an imposed wait was harder to explain. Validation
missed a 20 ms deadline by **2.667 µs**, and the next job could not
start. The simulation ran for another six seconds before a series of
controller refusals ended it. Recomputing the two losses separately
let that trajectory finish. Recomputing both together reproduced the
stop. That interaction occurred on one of three exposed sensor seeds.

The [next experiment](../ricci_boundary/README.md) varied measured
worker return around 40 ms. With protected reservations and one
pending observation, two comparable 41 ms interruptions became
completions. No scheduling rule won the full set of controls.

[Design and alternatives](DESIGN.md) · [Retained measurements](evidence)
· [Reproduce](#reproduce) · [Prior one-worker model](../ricci_research/OCCUPANCY.md)

## The task and the clocks

A separate process runs the original Ricci Brain 01 controller with
OSQP while the driver advances the simulated plant. Each new input has
20 ms from nominal release to receiver validation. Selection for the
next interval uses a checked reply or the original local fallback.
A late reply cannot change the chosen command. A job that ran can
still change the worker's memory. A job skipped while busy cannot.

We timed dispatch, computation, validation, acknowledgment, worker
availability and the write to MuJoCo on one shared development Mac
(arm64, macOS 14.4, Python 3.12.13). We also recorded simulated
actuator forces through ten substeps per interval. Except at startup,
the nominal observation age is 4 ms at release and 24 ms at the
intended write on the simulation clock. The host can write later.
There was concurrent host activity during part of the first comparison.
The records cannot identify the OS cause of an individual delay.

Completion requires the [original task](../../src/nisayon/engine/contact_rules.py)
through tick 650, continued stable setdown, withdrawal of **both** palms
to at least 50 mm over ticks 715–725 and return to 30 ± 8 mm for
inspection over 790–800. Three consecutive refusals stop the run.
An interrupted attempt remains unresolved.

| Measured comparison | Attempts | Completed through inspection | Intervals observed | Acquisition time |
| --- | ---: | ---: | ---: | ---: |
| [Delay placement](PLAN.md) | 12 | 10 | 8,456 | 184.02 s |
| [Wait methods](PACE.md) | 6 | 6 | 4,800 | 103.68 s |
| [New sensor draws](TRANSFER.md) | 9 | 8 | 6,850 | 147.79 s |
| [Dispatch methods](DISPATCH.md) | 12 | 6 | 6,176 | 136.87 s |

These are 39 paced simulation histories across different interventions.
Their 26,282 intervals include every stop. Each history reproduced
from reset using its recorded starts and eligibility. Replay regenerates
the observations and checks the controller, delayed commands, motion,
effort and task. It cannot recreate host timing. The comparisons reuse
conditions and do not estimate a population success rate.

## The worker can be busy after the result arrives

We first checked six fixed schedules (36.03 s). Every schedule shared
with the earlier study matched its motion through 650 or termination.
The new control C moved the delay past acknowledgment. An earlier
setup attempt stopped at the torque type check. Converting simulator
scalars to plain numbers at the boundary allowed the strict check to
remain in place. We reran the fixed controls with the retained metadata.

On the actual local path the imposed wait held a started job until
**at least** 30 ms from its release. A reservation removed that hold.
It provided no guarantee of availability or completion. We ran the six
conditions once in each order, keeping the 150 g reset and seed 11.

| Condition | Reservations | Wait location | Completions |
| --- | --- | --- | ---: |
| Ordinary | All | None | 2/2 |
| A | 225, 228 | Before reply | 2/2 |
| B | 226, 228 | Before reply | 0/2 |
| C | 226, 228 | After acknowledgment | 2/2 |
| D | 227, 228 | Before reply | 2/2 |
| E | 227, 230 | Before reply | 2/2 |

Both B/C comparisons had the same past and the same proposal at 225.
The first differences were the selected command at 225, simulated
application, force and state at 226, and sensor input at 227. In B,
the receiver had no timely result at 225, no new start at 226 and
another miss at 227. In C it could use the first result while the
worker remained occupied. Moving a *deferrable* operation past the
reply deserves testing. This intervention imposed a wait artificially.
No necessary validation was deferred and no controller was sped up.

All twelve outcomes agreed with the fixed schedules. Ten had identical
full motion. There were 8,434 starts and 22 unavailable releases.
Of 8,412 starts without a hold, all validated by the deadline. Two
still left the worker unavailable at the next release. For instance,
the first ordinary run at 265 validated in 16.262 ms, acknowledged
in 22.694 ms and reported availability in 30.485 ms. Sixteen starts
had a pre-reply hold and six a post-acknowledgment hold. Integration
overran four edges. The backup was ready at all 8,456 edges.

## A faster wakeup did not pass the full test

In [384 isolated waits](WAKE.md) the median overshoot was around 2.8 ms
for select, sleep and the native Mach absolute wait. A [staged wait](pace.py)
sleeps for three quarters of the remaining time twice, recomputing
the interval each time, then waits to the original edge. It uses no
spin or priority change. In the first two orders it lowered median
software write lag from 2.794–2.936 ms with select to 0.146–0.147 ms.
Both staged attempts finished. One validation was late at 424 and
the worst staged write lag reached 7.756 ms.

We fixed the [criterion](TRANSFER.md) before drawing three new noise
seeds. Each block used one placement per method in a rotating order.
The ranges below cover the three per-run statistics. The 450-interval
Mach run contributes its observed prefix.

| Driver wait | Median write lag | 99th percentile | Completed |
| --- | ---: | ---: | ---: |
| Select | 2.803–2.814 ms | 3.555–3.734 ms | 3/3 |
| Mach absolute | 2.794–2.883 ms | 3.537–3.790 ms | 2/3 |
| Staged | 0.146–0.152 ms | 0.238–0.259 ms | 3/3 |

Staged had the lower median and 99th percentile in every block.
Combined driver and worker CPU for a full attempt was 9.52–9.91 s
with staged and 9.53–9.84 s with select. The **all-nine completion
criterion failed**. Select and staged tied on task completion. Keep
the original reference. The smaller delays justify further measurement.

## Why did the guard stop much later?

On seed 2451850191 the first Mach run had the following events relative
to nominal release 134. [Read the original record](evidence/transfer/1.json.gz).

| Event | Elapsed |
| --- | ---: |
| Driver woke | 6.197000 ms |
| Backup and input prepared | 6.782875 ms |
| Dispatch began | 15.510875 ms |
| Worker entered controller | 16.697458 ms |
| Controller returned | 19.833000 ms |
| Receiver received reply | 19.956125 ms |
| Receiver validated | **20.002667 ms** |
| Receiver observed worker ready | **20.381292 ms** |

Controller elapsed time was 3.136 ms, including 3.134 ms of thread CPU.
The budget also covered the time before dispatch and after return.
Even with an earlier validation, a start at 135 would still depend
on when the worker was ready.

In the [diagnostic experiment](LOSS.md), we changed two decisions
independently and recomputed every later observation. At 134 the worker
always ran. At 135 we could omit its update entirely. We made no timing
assumption about the cost of a missing job.

| Withhold result 134 | Skip job 135 | Seed 2451850191 | Other two seeds |
| --- | --- | --- | --- |
| No | No | Completed, matched staged history | Both completed |
| Yes | No | Completed | Both completed |
| No | Yes | Completed | Both completed |
| Yes | Yes | Stopped after 450, matched Mach history | Both completed |

All twelve diagnostic trajectories replayed. The first of the terminal
three vetoes was **313 releases after 134**. Calls 447–449 all validated
within 15 ms. The solver exhausted its iterations twice, then reported
a solution with a normalized residual of 2.959 against a limit of one.
The controller rejected all three. This diagnosis is conditional on
the two interventions and the exposed trajectories. It leaves the
failed timing test unchanged.

## Can protecting a reservation save the task?

We compared immediate dispatch, one pending observation with its original
deadline, and deliberately omitting 225 and 227 to keep the worker free.
All used the same staged driver wait. We repeated case B and a clear
control on seed 11 and the newly drawn 4102843576, reversing order.
All four groups shared motion, commands and observations before the
decision and the same incoming state at 225.

| Dispatch rule | Held completions | Clear completions | Intervals before each held stop |
| --- | ---: | ---: | ---: |
| Immediate | 0/2 | 2/2 | 228 |
| One pending | 0/2 | 2/2 | 228 |
| Protect reservations | 0/2 | 2/2 | 232 |

The pending input at 226 validated late once and expired before start
once. Protecting both reservations produced timely accepted results
at 226 and 228 in both held runs. The next delayed job at 229 validated
late and occupied the worker for **41.104 and 40.393 ms**. Both 230
and 231 were then unavailable. With immediate starts, crossing two
20 ms periods here exhausts the guard. Returning earlier would restore
an opportunity. A new command would still need to pass validation
and the controller's checks. In each clear control protection also
discarded two available updates. **No scheduler earned a task advantage.**

The next discriminating test would control host load and vary the
measured return time around 40 ms, keeping the same computation and
including false forecasts. Separate a deferrable transport delay from
required computation. An independent device timestamp and effort
reference are still needed for a physical application claim. The local
adapter does not extend the original session export and resume contract.

## Reproduce

From the checkout root use Python 3.12. The [locked environment](../ricci_brain01/uv.lock)
supplies native dependencies. The six readers also work without the
simulator using the repository's base Python environment.

```sh
(cd experiments/ricci_brain01 && uv sync --frozen --python 3.12)
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
P="$PWD/experiments/ricci_brain01/.venv/bin/python"
M=experiments.ricci_timing
for check in review wake pace_review transfer_review loss dispatch_review
do
  "$P" -m "$M.$check" || exit 1
done
for check in review pace_review transfer_review loss dispatch_review
do
  "$P" -m "$M.$check" --replay || exit 1
done
"$P" -m pytest --import-mode=importlib -o addopts='' -q \
  experiments/ricci_timing experiments/ricci_research \
  experiments/ricci_brain01/tests experiments/ricci_brain02/tests
```

The first loop verifies retained records. Use `review --full` for
per-attempt timings. The second loop reruns the native computations.
It checks exact histories on the recorded numerical stack. A different
solver build or architecture can cause disagreement. Review such
differences before comparing measurements.

To acquire new measurements use a new directory for every campaign.
Keep the raw output apart from the published packet. The Mach comparisons
require a compatible macOS clock. The loss experiment uses the three
published seeds, even if a new timing campaign draws different seeds.

```sh
out=$(mktemp -d)
"$P" -m "$M.run" fixed "$out/fixed"
"$P" -m "$M.run" paced "$out/paced"
"$P" -m "$M.retain" "$out/fixed" "$out/paced" "$out/records"
"$P" -m "$M.wake" --acquire "$out/wake"
"$P" -m "$M.pace" "$out/waits"
"$P" -m "$M.transfer" "$out/noise"
"$P" -m "$M.loss" --acquire "$out/diagnosis"
"$P" -m "$M.dispatch" "$out/dispatch"
```

The frozen plans, byte identities and recorded outcomes are separate.
[The main reader](review.py) pins the fixed and paced records, the
[wait reader](pace_review.py) pins the first comparison, and
[the follow-up identities](pins.py) bind the remaining studies.
Checks establish agreement with those trusted bytes. No independent
measurement, real-time guarantee or physical actuation follows.

On 15 December the Ricci command above passed 182 tests, including
32 timing checks. In the separate base environment the [247 selected
Nisayon tests](../ricci_research/README.md#verification-on-15-december-2026)
also passed. The test counts describe software verification. The table
above counts measured simulation attempts.
