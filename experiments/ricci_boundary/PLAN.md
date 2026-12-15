# What must be known before the worker starts?

15 December 2026 · Fix before drawing the sensor seed or timing a trial

In the [last comparison](../ricci_timing/README.md) the result at
229 arrived late. Both protected attempts lost 230 and 231 because
the worker returned just after 40 ms. Two explanations are possible.
The worker may have to return earlier, or the next observation may
still be usable during its remaining budget. Keep the three-refusal
guard and the entire 800-interval task, including inspection.

## What cannot be scheduled

A single nonpreemptive worker gets one opportunity every 20 ms. A
started job with a forward hold cannot reply before the assigned
floor from **nominal** release. A missed release cannot be retried
with a newer deadline. Count three consecutive refusals as a stop.
Use the original two reservations in the six releases 225–230.

* B reserves 226 and 228. With a 41 ms floor on every other job,
  starting 225 precludes its own admission and a timely 226 even
  with pending dispatch. Release 227 is itself slow. Starting 225
  forces a stop by the end of 227.
* A reserves 225 and 228. Skipping 225 leaves only slow 226 and 227.
  That choice forces a stop at the same point.

These patterns are indistinguishable before committing to 225 when
only the same B forecast is provided. For any common decision history,
starting with probability p gives completion probability at most p
in A and at most 1 − p in B. The smaller is at most one half. No
independence of later observations is needed. Check the two implications
by exhaustive finite scheduling with optimistic service for unheld
calls. Include pending work. This upper bound assumes no peek at the
current hold, early probe, preemption, extra worker, changed guard
or alternative acceptable local controller. It is a bound on this
decision problem, independent of the plant. It predicts no successes.

A separate information control gets the correct A or B label before
225. Omit every predicted slow job. Test whether that one bit suffices
for **these two patterns on this task**. No claim that Ricci can
predict the label. Compare both to an unchanged B forecast. Charge
each omission, including unnecessary ones.

## Measured comparison

Keep the original sensor pipeline, policy, receiver, local fallback,
nominal edges, CPU accounting, simulated actuator and service checks.
Use the [staged wait](../ricci_timing/pace.py) in the driver throughout.
For the worker, compare a 30 ms pre-reply floor with the original
single wait and the staged wait, leaving the same mandatory work.
Also use a staged floor of 41 ms. These are deliberate transport
disturbances. Record actual return times and overruns separately.

Run five rules on four conditions, always forecasting B.

| Rule | Omit | Start eligible work |
| --- | --- | --- |
| Immediate | Nothing | Only if ready by release |
| Pending | Nothing | Before original edge |
| Protect | 225 and 227 | Only if ready by release |
| Protect with pending | 225 and 227 | Before original edge |
| Skip predicted late jobs | 225, 227, 229, 230 | Only if ready by release |

Use B at 30 ms staged, B at 41 ms staged, A at 41 ms staged and
an ordinary control without holds. Add the 30 ms single-wait B control
for protect and one correct-forecast skip trial on A. Its B counterpart
is already in the panel. Twenty-two trials per load. Run each pair of
load levels consecutively with alternating order. Rotate rule order
between conditions. Start fresh processes and plant resets. Use one
common new 32-bit sensor draw across all 44 attempts to separate load
from sensor variation. Record the draw and order before execution.
No backfill. No earlier seed or reserved confirmation case.

Use either no added load or one additional process repeatedly verifying
the SHA-256 of the same in-memory record. Measure its process CPU,
hash count and coverage of the whole episode. Require at least 0.50
CPU seconds per elapsed second in that process on each loaded attempt.
Log setup, worker, driver and elapsed costs separately. This bounds
the imposed workload. Other host activity is uncontrolled.

## Read the result

* For aligned B trials with an accepted 228 and late 229, test the
  forced-stop implication for immediate dispatch with readiness
  strictly beyond 40 ms. In the protect comparison require the same
  incoming history at 229. Look for actual application of the recovery
  command at 232 and completion. A shorter wait alone demonstrates
  no recovery. Isolate the wait change with the two 30 ms trials.
* A pending rescue requires both protected pending B41 runs to finish
  after readiness beyond 40 ms, with 230 expired and 231 admitted
  before its own edge. The corresponding protect runs must stop.
  The comparison with skipping all predicted late jobs is mandatory.
  A tie with that simpler rule defeats a claim of superiority.
* Require complete incoming histories through the input at 225 for
  each comparison. For the information control require all four
  label-informed attempts through inspection and both corresponding
  incorrect A predictions interrupted by 227. Check actual starts
  and every downstream signal on replay. A failed match leaves the
  corresponding measured contrast unresolved.
* A general dispatch gain requires more completions than every other
  fixed-forecast rule on **each** load across the three held conditions,
  both clear attempts complete, matching prefixes, measured load
  coverage and no missing replay. Report ties, stops and unmet
  conditions. Do not pool this designed panel as a reliability rate.

No hardware timing, unknown-outage detection, solver improvement,
physical safety inference or change to the original session contract.
