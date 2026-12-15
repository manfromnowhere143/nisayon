# When a timely command leads to a stop

15 December 2026 · N123 · Ricci Brain · G1 simulation

**Both schedules that yielded between files eliminated missed starts.
Neither improved the number of completed tasks.** In six fresh paired
resets, the worker that finished a batch at once completed all six tray
services. The fixed schedule finished four and the time budget finished
five. All twelve requested archive checks finished on time.

The three interruptions exposed a different problem. Nine commands
arrived in time and failed the same test at the right ankle. For each
of the six distinct sets of constraints, a [separate calculation](FOLLOWUP.md)
found a vector within every original row tolerance. Those vectors
never entered the controller.

That left a practical question. Could a second solve reach the
receiver in time and still finish the task? In the [next comparison](../ricci_recovery/README.md)
the receiver accepted all twelve retries. The original fallback
finished the same six of eight services.

[Design choices and sources](DESIGN.md) · [Reproduction](REPRODUCE.md) ·
[Confirmation records](evidence/confirmation/index.json) ·
[Measured outcomes and decision](evidence/confirmation.json)

## Where the time went

In [N122](../ricci_state/README.md) all eight interruptions ended in
three timing losses. A controller that took 32 ms could have spent
nearly all of it computing or very little. The distinction matters if
we intend to shorten the computation.

![Two calls took about 32 ms. One used 3.15 ms of thread CPU and the other used 28.41 ms.](clocks.svg)

The [first experiment](PLAN.md) placed known disturbances at different
points in the exchange. A rule that saw elapsed time and thread CPU
identified 48 of 48 single disturbances or shams and abstained on eight
mixtures. The elapsed-only rule identified 32 and abstained on 16 long
calls. Given only those 16 and their two possible labels, a retrospective
nearest-duration comparator identified 13. The figure shows the closest
opposite pair, selected after the run.

These are repeated probes across four runs on two exposed resets.
The [diagnostic results](DIAGNOSIS.md) include the [probe records](evidence/diagnosis.json),
cost of extra tracing and application to the earlier failures.
The clocks cannot tell us why the OS delayed a thread. One large gap
began after the command was already late.

## A timely reply can still occupy the worker

In [development](evidence/development.json), the receiver validated one
command after **4.275 ms**. The worker then checked 106 historical
archives. The dispatcher learned the worker was free after **43.471 ms**.
The next observation expired. That run finished the tray service.
All three development runs completed both obligations, with different
histories before the request. We kept those runs out of confirmation.

The check was an assigned competing task. There is no evidence that
it caused the N122 failures. We chose work that can yield without
deferring the current command's validation. All three rules used one
worker, the original controller, the pending dispatcher, the same
79,188,712 bytes in memory and the original digest acknowledgement.
The receiver kept its 20 ms deadline. The separate 320 ms archive
deadline began at the scheduled release.

- **Batch** reads all 106 files in one turn.
- **Fixed** yields after eight files or at completion.
- **Budget** reads at least one file, then yields at a file boundary
  once the control job is at least 14 ms old.

The [rules and decision](SHARING.md) were
[frozen](https://github.com/manfromnowhere143/nisayon/commit/4686efd1e73fe610f35c2d6dfe1c830e6579c5e4)
before the [development gate and seed draw](https://github.com/manfromnowhere143/nisayon/commit/c01895da0daebfa24d7ed6b703023f81ba712e4f).
The six new sensor resets were paired across schedules. Each schedule
occupied each position twice. The host's incidental delays were live.
On every requested block, sensor, command, actuation and physical
histories matched across all three runs through the request tick.

## Six paired resets

A complete run reached setdown, withdrawal and inspection. Each cell
gives the task result and, when requested, the time in milliseconds
to finish the archive. A stop gives the number of intervals observed.
All three stops remain unresolved. There were no evaluator violations.

| Block | Sole friction | Request tick | Batch | Fixed | Budget |
| ---: | ---: | ---: | --- | --- | --- |
| 0 | 0.60 | None | Complete | Complete | Complete |
| 1 | 0.65 | 680 | Complete · 43.22 | Complete · 265.50 | Complete · 94.54 |
| 2 | 0.60 | 299 | Complete · 43.40 | Complete · 266.26 | Complete · 71.26 |
| 3 | 0.65 | 299 | Complete · 37.86 | Stop at 382 · 265.25 | Stop at 382 · 69.42 |
| 4 | 0.60 | 680 | Complete · 41.97 | Complete · 265.69 | Complete · 72.19 |
| 5 | 0.65 | None | Complete | Stop at 350 | Complete |

In block 3 batch lost the completed reply at tick 300 and missed the
start at 328. Both other schedules delivered every reply on time.
They stopped after three consecutive controller vetoes. In block 5
there was no archive to schedule. Its single disagreement cannot be
credited to a choice of file count. [Replaying the losses separately](FOLLOWUP.md)
shows how opposite responses arose.

### Uncertainty and decision

Joint success required both the robot task and any assigned check.
Task and joint counts were identical. The unit of comparison is one
paired reset. The third column shows how much the observed difference
changes on removing one reset. The last column allows each unresolved
motion to have either outcome. Both ranges are sensitivity checks.

| Difference | Wins / losses / ties | Omit one reset | Unresolved motion |
| --- | --- | ---: | ---: |
| Fixed minus batch | 0 / 2 / 4 | −40 to −20 pp | −33.3 to 0 pp |
| Budget minus batch | 0 / 1 / 5 | −20 to 0 pp | −16.7 to 0 pp |
| Budget minus fixed | 1 / 0 / 5 | 0 to +20 pp | −16.7 to +33.3 pp |

Neither alternative earned the required two matched task wins against
batch. Six resets on a shared host cannot establish a general ordering.
Keep Ricci's controller and worker unchanged. The added archive task
belongs to this experiment. Physical validation remains with N117.

## Measured cost

| Schedule | Started / intervals | Late | Missed starts | Vetoes | Fallbacks | Driver / worker CPU, s | Wall with drain, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Batch | 4,796 / 4,800 | 1 | 4 | 24 | 29 | 30.58 / 22.80 | 103.31 |
| Fixed | 3,932 / 3,932 | 1 | 0 | 26 | 27 | 24.46 / 19.59 | 85.58 |
| Budget | 4,382 / 4,382 | 0 | 0 | 24 | 24 | 27.57 / 21.31 | 94.63 |

All 74 vetoes carried the controller's `infeasible` label. The 18 at
startup also recorded `missing_sensor`. Ending early shortened the
observation time. Smaller total costs for interrupted runs say little
about efficiency. The full [per-trial report](evidence/confirmation.json)
includes every loss tick, consecutive refusals, solver iterations,
constraint residuals and the timing of the exchange.

| Schedule | Median preload, ms | Median archive CPU, ms | Median archive finish, ms | Turns per check | First availability, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Batch | 33.58 | 37.64 | 42.59 | 1 | 37.97–43.68 |
| Fixed | 34.88 | 36.02 | 265.60 | 14 | 6.91–7.69 |
| Budget | 33.27 | 36.51 | 71.72 | 4–5 | 14.12–14.39 |

Preload covers six trials per schedule. The remaining columns cover
four requests each. First availability runs from the request release
to the dispatcher's receipt of the first availability notice. Archive
CPU sums the measured per-file thread CPU. Worker process CPU above
includes the exchange and log drain. Recording the four diagnostic,
three development and eighteen confirmation runs took 69.96, 52.28
and 285.81 seconds respectively, including retention. Native replay
reproduced **18,714 intervals** using each run's measured calendar.
It does not reproduce host contention.
