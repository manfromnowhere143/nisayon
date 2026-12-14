# What does a robot keep after it misses a command?

14 December 2026 · G1 simulation · [Run or review](../../../../examples/qualification/command_delivery/README.md) · [Study pins](index.json) · [Costs and source revisions](runs.json) · [Verification](verification.json)

A late command can be discarded while its computation still changes the
next action. I tested that distinction after a [tray experiment](../contact-transition-2026-12-14/README.md)
stopped before setdown. In one follow-up the robot received identical
temporary torques twice. Updating the filter on the intervening packet
changed whether the robot subsequently fell. A [separate experiment](AUDIT.md)
found that prediction without a new foot correction also led to completion.

**No controller passed the timing gate.** I left fresh confirmation closed.
The [16 installed repeats](INSTALL.md) matched every simulated trajectory.
One previously timely measurement exceeded its budget on the repeat.
The follow-ups below explain what affected these exposed histories. They
do not replace the original result.

```sh
uv run --frozen python -m examples.qualification.command_delivery.review --full
```

From the repository root this checks eight archives, **158 simulations**
and 104,916 control intervals. The expected [index](index.json) SHA-256 is
`0f06ec1c4329705cd6f9af333da62a04a6ed82b5b2c56be8997c5c4388443ed8`.
The [reader](../../../../examples/qualification/command_delivery/review.py) returns
`winner = null` and `confirmation = not_opened`. A zero exit means the
review completed. Use the recorded decision to determine eligibility.

## A better numerical answer can arrive too late

I kept the 20 ms command deadline, G1 model and original task limits.
Each change starts from reset. The simulated plant, sensor stream and policy evolve together.
After lifting, stepping and releasing, both hands must withdraw and then
reach inspection height in the same world.

The [original decision](DECISION.md) compares a 70 mm lift on the
changed contact and controller with a controller change on the original
soles, on four exposed resets each. The original solver is OSQP. The
dense alternative uses PIQP on every control solve after startup. The
two selective alternatives solve the same problem again with PIQP if
OSQP returns a finite solved point outside the original row bounds.
One intervenes immediately. One waits for two prior refusals.

Each cell counts complete tasks including both service operations.
Fixed timing gives each started job exactly its command interval.
The measured arm charges the policy through return of the guarded
command and skips occupied releases. Times exclude device transport.

| Numerical policy | Fixed clock | Measured clock | Extra or substituted solves, fixed / measured | Late calls, fixed / measured | Measured trial wall, s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 6/8 | 6/8 | 0 / 0 | 1 / 2 | 48.83 |
| Dense throughout | 4/8 | 4/8 | 5,089 / 5,089 | 0 / 0 | 43.90 |
| Immediate retry | 8/8 | 7/8 | 22 / 18 | 2 / 3 | 50.95 |
| Last opportunity | 8/8 | 6/8 | 2 / 1 | 1 / 2 | 44.86 |

The original stopped twice on both clocks. Dense substitution produced
four falls on each clock. The other measured shortfalls were unresolved
stops. Shorter runs reduce cost by losing observations. In the fixed
comparison all eight original trajectories reproduced the earlier
[guard packet](../contact-transition-2026-12-14/guard.nisayon.zip).
The two last-opportunity calls took 5.993 and 5.288 ms. Their largest
normalized row violations fell from 3.096 and 2.615 to less than
0.000001 against a limit of one. Both passed the original checks.

None of the seven overruns in the measured arm happened on a retry.
They occurred in five histories. The traces locate missed deadlines.
They cannot isolate the contribution of host scheduling or bound future
latency. No arm preserved every task with every call on time across
both clocks. The four proposed fresh conditions were never generated.

## What one missed release costs

For a free, nonpreemptive worker with period P, a job lasting D > P
displaces ⌈D/P⌉ consecutive commands under the skip rule. That includes
its own discarded output. Three consecutive refusals end the simulation
without evidence of a safe stop. An independent local supervisor uses
the last admitted torque and observed joint velocity at each affected
edge. The next timely job can still fail the numerical checks.

First I [forced](challenge.nisayon.zip) each of the two last-opportunity
calls one nanosecond past the deadline. Both original stops returned.
An ordinary miss and its following skip on a third history still allowed
completion. Then I [moved a single delay](WINDOW.md) across the three
original refusal positions in each of the two affected cases. All eight
predicted forced stops occurred. The absence of a forced stop did not
guarantee completion.

| Six identical imposed delays per method | Completed | Fell | Unresolved |
| --- | ---: | ---: | ---: |
| Original | 0 | 0 | 6 |
| Dense throughout | 3 | 3 | 0 |
| Immediate retry | 6 | 0 | 0 |
| Last opportunity | 2 | 0 | 4 |

Waiting until the last opportunity saved twenty extra solves in the
fixed comparison. It lost four completions relative to immediate retry
on this interruption panel. The delays are authored tests.

## Keep one pending observation

I [recreated all seven interruptions](PENDING.md) with the recorded
service times through each selected miss. All subsequent states were
simulated again. A worker that becomes free within a pending input's
interval can still use the time left. The output must meet its original
deadline. Every issued command retains the original numerical and
supervisor checks.

| Treatment after the missed job | Completed | Fell | Unresolved |
| --- | ---: | ---: | ---: |
| Skip, then 10 ms jobs | 3 | 1 | 3 |
| Start pending input and finish exactly at its edge, then 10 ms jobs | 7 | 0 | 0 |
| Finish one nanosecond beyond that edge, then 10 ms jobs | 4 | 0 | 3 |
| Skip, then charge newly measured job times | 3 | 1 | 3 |
| Keep one pending input, then charge newly measured job times | 6 | 0 | 1 |

At release 122, 40.479583 ms of work left 19.520417 ms for the first
available pending job. It completed in 2.972916 ms. At release 92,
56.993416 ms left 3.006584 ms. The next policy call took 3.047000 ms.
The controller missed the edge by 40,416 ns and the run stopped.
The two measured suffixes have separate host jitter. Two pairs of
interruptions share earlier history. These counts describe seven
interventions and give no population success rate.

## Same torques, different next action

![Pelvis height from the two archived runs. The timestamp-only run fell at 9.58 s. The filter update preserved a full 16 s run.](observation.svg)

The one-nanosecond-late arm finished one more task than skipping, even
though it discarded the command. At release 175 of measured trial 5
the job took 39.344333 ms. Both arms used the same temporary commands
at 175 and 176. The choice at 176 first changed the proposed and
issued torque at 177. That torque first reached the plant during
interval 178. In the missed-update trajectory a joint limit failed
at sample 468 and the pelvis fell below 0.45 m at sample 479.

I [crossed the solver's previous point with the rest of the worker](MEMORY.md)
in all four histories with room to continue after two refusals. Both
unchanged endpoints reproduced their entire trajectories in each case.
At 175 both earlier worker states led to a fall and both updated states
finished, regardless of the solver point. In two other cases the mixed
states matched neither complete endpoint. A warm start can still matter.

I then [processed just the contact estimate](OBSERVATION.md), without a
new command solve, and compared it with marking the sample seen. All
four timestamp controls reproduced skipping. The filter completed the
four tasks and reproduced **three of four** predicted trajectories.
The prediction was the updated worker with its **earlier** solver point.

| Missed release | Available ns | Filter ns | Predicted trajectory reproduced | Full update before solve, ns | Full update fits |
| ---: | ---: | ---: | --- | ---: | --- |
| 72 | 16,221,708 | 598,042 | Yes | 561,375 | Yes |
| 200 | 18,456,750 | 666,000 | Yes | 806,791 | Yes |
| 175 | 655,667 | 528,209 | Yes | 714,708 | No |
| 378 | 11,691,833 | 897,834 | No | 840,083 | Yes |

These are individual observations in separate executions. The last two
columns use the arm that retained landing state. Fixed timing allowed
the experiment to measure the consequence of an update even when the
recorded work would not fit. At 175 the full update missed the available
interval in both arms. The filter had 127,458 ns left before accounting
for dispatch. In the [installed repeat](INSTALL.md) it exceeded the same allowance by
144,541 ns. This rules out treating the measured slack as a guarantee.

## A reference that depends on one reading

At release 378 the filter-only prediction failed. The controller waits
for three observations of left support, then uses the estimated foot
position as a reference. I [tested the landing update](LANDING.md) by
processing the latched input right up to the solver boundary. One arm
kept the landing state. The other deferred that change. Neither solved
for a new command at the skipped release.

The retained counts were 2 → 3 → 3 and 2 → 2 → 3. The estimated
foot anchors differed by **0.22824 mm**. At job 380 the same input
and task time produced a maximum torque difference of 0.0076622 N·m.
The first different integration state followed in interval 381.
Both trials completed. Keeping the landing state reproduced the earlier
worker-state prediction. Deferring it reproduced the filter-only path.
All eight new trajectory predictions held across the four histories.
The earlier failed prediction remains part of the record.

The two mechanisms have different consequences. At 175 advancing the
estimate changed the task outcome. At 378 the timing of the
reference changed actions without changing the outcome. These are
exposed, selected G1 simulations. Neither result establishes a universal
policy for handling a missed deadline.

I then [separated prediction from foot correction](AUDIT.md) in 48 more
simulations. At 175 the estimator could reuse the previous inertial
reading and still finish. Moving the delay one release earlier or later
also let the timestamp control finish. Those results narrow the
interpretation of this pair. They leave the original comparison intact.

## Accounting and reproducibility

The [run record](runs.json) includes the acquisition revisions, commands,
thread settings and disjoint trial costs. The [index](index.json) includes
archive sizes, export and reread times. I used an Apple M1 Pro, macOS 14.4
arm64, Python 3.12.13, MuJoCo 3.3.2, NumPy 1.26.4, SciPy 1.13.1, OSQP
1.0.4 and PIQP 0.8.1 with the [native lock](../../../../experiments/ricci_numerics04/native/uv.lock).

| Archive | Trials | Intervals | Invocation wall, s | Trial CPU, s |
| --- | ---: | ---: | ---: | ---: |
| [Fixed](fixed.nisayon.zip) | 32 | 23,344 | 209.271 | 200.993 |
| [Measured](measured.nisayon.zip) | 32 | 21,355 | 190.191 | 182.979 |
| [Injected](challenge.nisayon.zip) | 3 | 1,447 | 13.880 | 12.874 |
| [Interruption positions](window.nisayon.zip) | 24 | 13,447 | 120.915 | 116.279 |
| [Pending inputs](handover.nisayon.zip) | 35 | 20,686 | 195.771 | 185.283 |
| [Worker state](carry.nisayon.zip) | 16 | 12,158 | 146.532 | 129.606 |
| [Observation](observation.nisayon.zip) | 8 | 6,079 | 54.000 | 51.967 |
| [Landing](landing.nisayon.zip) | 8 | 6,400 | 56.731 | 54.385 |

The eight acquisition commands took 987.292 s in total. Their trial
timers covered 973.388 s, including setup 46.399 s, task 777.220 s,
withdrawal 74.822 s and inspection 74.947 s. The controller and the
14.774 s of shadow computation are nested. Process CPU across the
trials was 934.365 s. Export took 10.275 s and immediate independent
readback 8.974 s. These are local measurements. They exclude human,
model and physical costs. The separate preflight took 3.443 s in the
trial. The two-run smoke command took 10.985 s. The smoke used the
driver and adapter committed at `9b0e7e18` after the run. Subsequent
acquisitions verified their executing files against recorded bindings.

The [independent checks](../../../../examples/qualification/command_delivery/state_review.py)
use ordered observations, assignment identities, solver rows, action
bytes, contact flags and recorded state fingerprints. They trust
capture of the solver problem, sensor inputs, internal states, position
estimates, elapsed times and simulator dynamics. Byte identity checks
cannot certify physical truth or complete enrollment outside this study.

**Next test.** Measure input capture, dispatch, computation, supervisor
and actuator handoff on the intended runtime. Compare immediate retry,
one pending observation and bounded observation processing under the
same release trace. Preserve the stop if the remaining interval cannot
cover the required work. Reserve fresh task conditions only after the
timing gate passes. The [physical pilot](../../../engineering/BRAUDE_PILOT.md)
has separate measurement requirements.
