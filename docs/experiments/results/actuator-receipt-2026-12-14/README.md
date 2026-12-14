# When can the robot try again?

14 December 2026 · G1 simulation · [Run and review](../../../../examples/qualification/actuator_receipt/README.md) · [Initial decision](DECISION.md) · [Follow-up](WORKLOAD.md) · [Costs and pins](runs.json) · [Checks](verification.json)

A sender can be waiting for an acknowledgment while a receiver already
has a usable command. I tested whether letting the receiver use that
command would give the robot another chance to finish. In the 180 g
tray task it did. A later delay took the opportunity away.

I retained **28 simulations, 16,850 control intervals and five archives**.
Two more runs from an installed wheel check reproducibility. All conditions
are exposed. Fresh confirmation remains closed.

```sh
uv run --frozen python -m examples.qualification.actuator_receipt.review
uv run --frozen python -m examples.qualification.actuator_receipt.comparison
```

The first command checks the five archives. The second compares timing
evidence and verifies the installed repeat. The [first reader](../../../../examples/qualification/actuator_receipt/review.py)
requires the expected archive hashes, rechecks enrollment and derives
each outcome from the retained records.

## A policy timer missed one deadline

I kept the [last-opportunity retry](../command-delivery-2026-12-14/README.md)
and original G1 task. A second process now prepares a temporary torque
from the last accepted command and joint velocity, checks a proposal
and returns a matching receipt. Validation and reply are two different
events. The 20 ms edge is inclusive. A result at release k first
affects interval k + 1. After three consecutive refusals the simulation
ends without assuming recovery.

All eight ordinary runs completed setdown, withdrawal and inspection.
Of 6,400 releases, 6,397 started jobs. Three validations were late.
The sender missed the next release on each occasion. At release 675
of the 195 g joint change, the policy took **16.783 ms**. Dispatch
started at 21.428 ms, validation finished at 24.835 ms and the sender
checked the reply at 25.107 ms. A policy-only timer missed the first
overrun. The other two occurred on the controller-only change at
releases 541 and 755. **All three were already late at dispatch.**
The sender's own measurements sufficed in every ordinary case.

Temporary torques were prepared within one period in these local runs.
The maximum measured preparation time was 9.864 ms. A latched simulated
observation was 4 ms old at release and 24 ms old at the command edge,
apart from the empty startup observation. The measured software clock
starts at input handoff. Simulated sensor time is a separate quantity.

## A late reply can describe a timely command

In the [intervention](stall.nisayon.zip) I held the receiving process
until at least 23 ms after handoff, either before or after validation.
Every other release used a fixed schedule in this first test.
I checked the same state, sensor history, previous torques, proposed
action and fallback at the retry. Both rules charged the sender
through its reply. The only difference in eligibility was which event
had to meet the command edge.

| Delay location | Rule | 180 g at 313, validation / reply in ms | 220 g at 332, validation / reply in ms | Completed |
| --- | --- | ---: | ---: | ---: |
| Before validation | Require reply | 30.97 / 31.14 | 31.29 / 31.42 | 0/2 |
| Before validation | Use validation | 28.28 / 28.52 | 30.06 / 30.19 | 0/2 |
| After validation | Require reply | 6.70 / 30.15 | 5.13 / 26.62 | 0/2 |
| After validation | Use validation | 6.22 / 31.61 | 5.20 / 32.15 | 2/2 |

The six shorter runs are unresolved. A controller that requires a reply
needs that evidence in time. A design with local authority at the receiver
can use validation. A delayed acknowledgment alone cannot tell an outside
observer which event happened first.

## Charge every release

The first comparison gave a favorable result under a restricted clock.
I then [charged the entire service history](workload.nisayon.zip)
from each complete late-reply receiver trajectory. Both rules received
the same validation and reply durations by release. Each run started
from reset and generated its own future states and observations.

| Measured schedule imposed | Require reply | Use validation |
| --- | --- | --- |
| 220 g, smoke | Unresolved after 333 intervals | Completed 800 |
| 180 g, intervention | Unresolved after 314 | Unresolved after 532 |
| 220 g, intervention | Unresolved after 333 | Completed 800 |

Both 220 g schedules come from the same reset. At 180 g, release 529
spent 54.05 ms in the policy. Validation took 59.46 ms from handoff,
and the reply took 62.93 ms. The next two releases could not start.
That loss erased the apparent completion even though the robot had
recovered at 313. Charging a recorded service pair is an intervention
on timing. The cost of executing a changed trajectory can differ.

## The recovery window

![Recovery under the 180 g timing intervention](recovery.svg)

I changed only the service times at 529. With no return delay the
worker was still occupied at 531. For the other three tests I kept
the original 3,472,250 ns return cost and shortened the time before
validation. Later delays at 573 and 607 stayed in the workload.

| Imposed occupation at 529 | 529 | 530 | 531 | Result |
| --- | --- | --- | --- | --- |
| 59,457,333 ns, immediate reply | Discard | Busy | Busy | Unresolved |
| 40,000,001 ns | Discard | Busy | Busy | Unresolved |
| 40,000,000 ns | Discard | Busy | Issued | Completed |
| 20,000,000 ns | Issued | Issued | Issued | Completed |

The [pair across the boundary](boundary.nisayon.zip) shares simulated
state and observations through 531. The worker must be free by the
second subsequent release to have another chance after this loss.
At exactly 40 ms the task reached 91 setdown samples. Both hands
cleared 57.25 mm during parking. Their maximum inspection error was
3.94 mm against an 8 mm allowance.

The one-nanosecond change tests a discrete rule. It does not measure
nanosecond control precision. Reaching 40 ms from the observed reply
would require removing **22.93 ms** from that exchange. Even the
observed policy duration alone exceeded 40 ms. This identifies where
a proposed correction must work. It does not supply that correction.

## How much timing history helped?

In 11,068 started jobs across [smoke](smoke.nisayon.zip),
[ordinary timing](natural.nisayon.zip) and the isolated intervention,
11 sender intervals crossed the deadline. Ten came from the deliberate
stalls. I hid the shared origin and assumed a relative rate tolerance
of 100 parts per million. This is a sensitivity test on one host.
The [calculation and limits](CLOCKS.md) distinguish this assumption
from measured clock calibration.

| Evidence through the checked reply | Undecided | Disagreements with the shared clock among decided jobs |
| --- | ---: | ---: |
| Dispatch and reply alone | 11 | 0 |
| Also use the previous exchange | 1 | 0 |
| Also use the two previous exchanges | 0 | 0 |
| Whole record including later evidence | 0 | 0 |

A competent two-prior comparison tied full review here. At 573, one
prior exchange left 19.894–21.656 ms possible. Two narrowed the interval
to 20.610–21.038 ms. The actual validation took 20.939 ms. This
observation belongs to the isolated run. The full timing intervention
stopped before 573. No retrospective decision can release an old command.

## Cost and scope

The [run ledger](runs.json) gives the source commits, solver calls,
additional solves, nested clocks, setup, task, withdrawal, approach and
export costs. Wall time below is the experiment's inner monotonic
interval. CPU covers the simulator and policy in the sending process.
Peer CPU is measured separately. The imposed schedules use no live peer.

| Frame | Trials | Intervals | Wall, s | Sender CPU, s | Peer CPU, s | Export / review, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Smoke | 2 | 1,133 | 12.55 | 11.26 | 0.49 | 0.41 / 0.33 |
| Ordinary | 8 | 6,400 | 64.94 | 59.14 | 2.47 | 2.24 / 1.73 |
| Isolated stall | 8 | 3,541 | 37.65 | 33.49 | 1.59 | 1.54 / 1.09 |
| Full schedules | 6 | 3,112 | 31.31 | 28.56 | — | 1.11 / 0.96 |
| Release 529 | 4 | 2,664 | 27.29 | 25.16 | — | 1.21 / 1.01 |
| Installed repeat | 2 | 1,133 | 13.35 | 11.66 | 0.61 | 0.45 / 0.36 |

The [protocol](DECISION.md) uses a local process pair, a simulated
plant and a synchronous sender. The receiver prepares a fallback on each
logical release. The simulator waits for the reply and then advances
according to the declared clock. A physical supervisor would have to
operate through a sender outage. The experiment cannot verify that
availability, the device latch, bus timing, recovery on hardware, a
future failure rate or a reduction in complete owner cost. No method
is promoted. Human effort, physical costs and model charges are unknown.

## Can the fallback still see the robot?

I [blocked one proposal](OUTAGE.md) while the simulated sensor stream
continued. The receiver prepared one of three fallbacks in time.
Calculating at the sensor input and running a separate process each
covered all three. The [source run and installed repeat](OUTAGE.md#what-happened-on-the-running-clock)
both stopped at the third refusal. Review these two additional
trajectories with `uv run --frozen python -m examples.qualification.actuator_receipt.review --outage`.

## Installed repeat

A wheel from source ran both [smoke conditions](installed.nisayon.zip)
outside the checkout. A separate base installation without the producer,
MuJoCo or solvers returned the same task and trajectory hashes for both
and reproduced the five-archive source report byte for byte. A wrong
external pin failed review. The second installed run also recorded late
validations at releases 29 and 636. Only release 332 controlled timing
in that pair, so the extra overruns stayed visible without changing its
trajectory. A timing claim would have to account for them.

## Integration checks

I retained the [inertial comparison](../command-delivery-2026-12-14/AUDIT.md)
when joining the two changes to the G1 reader. It checks that the solver
point agrees with the issued torque. This study also checks whether the
sender was occupied at the next release. The combined reader reproduced
the original, installed and inertial report hashes, plus this study's
full report and clock comparison. The [verification record](verification.json)
separates the base, native and combined checks. It also lists 57
source-file comparisons against acquisition revisions and 72 raw records
checked against their archive members.
