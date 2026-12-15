# N123 · Can the recorded clocks distinguish delays?

15 December 2026 · Development protocol · G1 simulation

Use the original digest acknowledgement, pending dispatcher, sensor
processing, controller, 20 ms validation edge, three-refusal stop and
full service through inspection. These are deliberate disturbances on
exposed N122 resets. No hardware timing guarantee follows from
a run on this shared development host.

## Design

Use two different exposed resets, with sole friction 0.60 and 0.65.
Run each twice with extra tracing off then on, reversing order on the
second reset. Within each pair use the same randomized arrangement of
seven probes once in each of two windows, one spanning landing and one
spanning withdrawal. Draw permutations only after freezing this protocol
and the evaluator. Interleave probes at least ten releases apart. Leave
host variation in the records. No retry, substitution or early success.

| Location | Intervention |
| --- | --- |
| Sham | No delay |
| Driver | Wait during request preparation |
| Dispatch | Wait after queue admission, before transmission |
| Call with little CPU | Wait inside the controller call |
| Call with CPU work | Spend 24 ms of thread CPU hashing a fixed buffer inside the call |
| Delivery | Wait between return and transmission of the reply |
| Mixed | Wait inside the call and again before transmission, 12 ms each |

Single waits target 24 ms of elapsed time. Clock overruns count.
CPU and sleep have equal nominal budgets in different clocks. No probe
is active at startup. The injection log is for checking placement and
actual cost only. A stopped run can leave exposures absent.

## Blind comparison

Give the diagnostic one release at a time, with relative durations only.
No tick, block, neighboring events, plan, arm, probe stamp or task result.
Compare a clock-only rule to one using the existing worker CPU clock.
Both use a 10 ms threshold on driver preparation, dispatch and delivery.
For the worker use a CPU signature from 18 ms of thread CPU, a wait
signature from 10 ms of elapsed time beyond thread CPU, or unresolved
for conflicting signatures. Without CPU evidence a long call remains
unresolved. A clean on-time observation is the sham prediction. Abstain
on missing data, unaccounted queueing, ambiguous or mixed signatures.
Also erase the CPU field of every recorded worker probe in a separate
read. Never modify the original log.

Report all scheduled cases, missing exposures and a confusion table.
For a development pass require at least 6 of 8 correct on each single
location and sham, no confidently wrong delayed location, at least six delivered
mixtures, abstention on every delivered mixture and erased CPU case, and more correct calls
than the elapsed-only rule. Require both trace settings to reach both
windows at least once. This gate evaluates detection only. The 56
opportunities share four trials and two resets.

## Measurement and limits

Compare worker and driver process CPU, task outcome, validation age,
lost starts and refusals per trial with extra spans on and off. Record
thread identities, CPU and elapsed durations at the driver, executor
and worker. Bound interprocess clock offsets by a timestamp exchange
at startup on the shared monotonic clock. Do not infer the scheduler's
decisions from elapsed minus CPU time. Replay each recorded calendar
with the native controller, recomputing observations and motion from
reset. A reader without replay may report observations only.

A passing diagnosis permits a separate experiment on one measured
source of interference. Freeze its competing treatments and decision
before drawing any confirmation seeds. Keep N117 separate.
