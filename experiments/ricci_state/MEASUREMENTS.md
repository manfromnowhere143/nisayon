# What the receiver and worker measured

The [plan](PLAN.md) assigned ten matched blocks on a shared development
host. The [source freeze](https://github.com/manfromnowhere143/nisayon/commit/ebd324de15b17f0fa44286606f21d74a438c8164)
preceded all 50 enrollment records. [Raw records](evidence/panel/index.json)
include seeds, order, source identities, timestamps, signals and per-call
diagnostics. The [report](evidence/report.json) preserves each outcome,
cost, reason count and numerical summary. The unit of comparison is a trial.

## Which trials completed?

Cells show integrated intervals. Every 800 met setdown, withdrawal and
inspection. Shorter runs stopped at the third consecutive fallback and
were unresolved. An asterisk marks a realized schedule with additional
timing losses, including any before reaching the assigned disturbance.
Ordinary means that the experiment imposed no extra delay.

| Block | Sole friction | Hold at | A | B | C | D | E |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 0.60 | Ordinary | 137* | 800 | 16* | 27* | 221* |
| 1 | 0.65 | 226, 229 | 53* | 70* | 800 | 800* | 800 |
| 2 | 0.60 | 299 | 621* | 800 | 800 | 800* | 800 |
| 3 | 0.65 | 680 | 800 | 800 | 800* | 800 | 800 |
| 4 | 0.60 | 298, 301 | 800 | 800* | 800 | 800 | 800 |
| 5 | 0.65 | Ordinary | 800* | 800* | 800 | 800 | 800 |
| 6 | 0.60 | 226, 229 | 800 | 800* | 800 | 800* | 800* |
| 7 | 0.65 | 299 | 800* | 800 | 120* | 800* | 800* |
| 8 | 0.60 | 680 | 800 | 800* | 800* | 800 | 800 |
| 9 | 0.65 | 298, 301 | 800 | 800 | 800* | 800 | 800 |
| **Completed** | | | **7** | **9** | **8** | **9** | **9** |

Only 27 schedules had exactly the assigned losses. Every interruption
occurred in the other 23. In block 1 the B run stopped at 70. The first
scheduled delay was at 226. Counting C and D as winners of that block
is correct for measured completion. It cannot establish an effect of
handling that later reply. In block 7 the same issue worked against C.

## Sensitivity to the ten blocks

A win means only the first arm finished. Differences are percentage
points. The first range drops each block once. The last column permits
every unresolved attempt to have arbitrary eventual completion if its
unobserved suffix were available. These are sensitivity bounds on this
panel. None is a population confidence interval.

| Comparison | Wins | Losses | Ties | Difference | Drop one block | Unknown suffixes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Feedback B vs original A | 2 | 0 | 8 | +20 | +11.1 to +22.2 | −10 to +30 |
| Restore C vs feedback B | 1 | 2 | 7 | −10 | −22.2 to 0 | −20 to +10 |
| Clear D vs feedback B | 1 | 1 | 8 | 0 | −11.1 to +11.1 | −10 to +10 |
| Always cold E vs restore C | 1 | 0 | 9 | +10 | 0 to +11.1 | −10 to +20 |
| Always cold E vs feedback B | 1 | 1 | 8 | 0 | −11.1 to +11.1 | −10 to +10 |

## Where the cycle went

There were 34,865 intervals, 34,796 started jobs, 97 deadline
rejections and 69 missed starts. Of the rejections, 55 came at assigned
holds and 42 elsewhere. Five of the 60 designated jobs were never
reached. Of the missed starts, 63 expired in the queue and six had no
fallback prepared by the edge. Simulator integration passed its nominal
edge 87 times. The simulation kept its original step and command order.

| Arm | Started | Late | Missed starts | Vetoes | Longest veto run | Fallbacks | Changed after feedback |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 6,397 | 23 | 14 | 34 | 2 | 71 | 0 |
| B | 7,258 | 19 | 12 | 38 | 2 | 69 | 0 |
| C | 6,524 | 21 | 12 | 29 | 2 | 62 | 21 |
| D | 7,210 | 16 | 17 | 33 | 2 | 66 | 16 |
| E | 7,407 | 18 | 14 | 33 | 2 | 65 | 0 |

All 167 controller vetoes were timely. The 50 startup vetoes recorded
both missing sensor and infeasible. The remaining 117 recorded only
infeasible. These runs had unequal exposure. The 333 fallbacks comprise
vetoes, deadline losses and missed starts. Every terminal refusal sequence
consisted entirely of timing losses. E clears before calculation, so
its numerical change never appears in the feedback column.

## Cost of the five paths

Medians over started jobs in microseconds. Treatment uses deadline
rejections only. The generation column for A and E times the digest
path after validation has computed the digest. The checkpoint column
for A measures the shared bookkeeping and for E includes clearing.
Post-validation ends when the receiver observes availability.
[Measurement definitions](DESIGN.md#measurement) explain overlap.

| Arm | Checkpoint | Generation | Feedback transport | Check | Late treatment | Post-validation | Available from release |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0.54 | 0.33 | 50.08 | 28.63 | 0.71 | 493.33 | 4,759 |
| B | 3.25 | 1.58 | 56.25 | 34.46 | 2.54 | 498.60 | 4,783 |
| C | 3.21 | 1.67 | 56.17 | 34.38 | 3.50 | 501.04 | 4,787 |
| D | 3.54 | 1.71 | 56.71 | 35.04 | 4.27 | 506.96 | 4,852 |
| E | 1.83 | 0.38 | 49.58 | 28.50 | 0.67 | 488.04 | 5,045 |

Within each block, subtract A's median from B's. Across the ten
differences, the median checkpoint increase was 2.73 µs, generation
1.25 µs and feedback transport 5.29 µs. The median change in time
from validation to availability was −4.13 µs, spanning −293.25 to
+24.92 µs across blocks. These measurements cannot resolve a stable
net improvement in availability. The primary comparison includes
every actual delay.

| Arm | Median iterations | P95 iterations | P99 normalized residual | Maximum normalized residual | P99 availability (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 75 | 275 | 0.245 | 3.264 | 10.74 |
| B | 75 | 275 | 0.247 | 3.264 | 10.61 |
| C | 75 | 275 | 0.234 | 3.250 | 12.12 |
| D | 75 | 300 | 0.255 | 3.264 | 12.58 |
| E | 125 | 550 | 0.767 | 3.244 | 11.87 |

The residual is the largest original constraint violation divided by
its row tolerance. The limit stayed at one. Startup calls without a
solve have no residual or iteration count. Order statistics describe
recorded jobs and do not measure numerical conditioning. Across blocks
the median paired increase in computation time for E versus A was
170 µs. The whole acquisition took 762.85 s including retention.
Driver CPU summed to 222.78 s. Worker CPU through log drain summed
to 171.18 s. These processes execute concurrently.

## Eight terminal sequences

For each unresolved attempt, the final three releases met the existing
stop condition. Values below are ages at receiver validation in ms
since the original release. A dash means a computation never started.
These records locate delay. They cannot attribute a stall to an OS
scheduler, application or other process.

| Trial | Arm | First release of three | First | Second | Third |
| --- | --- | ---: | ---: | ---: | ---: |
| [00](evidence/panel/00.json.gz) | A | 134 | 497.1 | — | — |
| [02](evidence/panel/02.json.gz) | E | 218 | 306.6 | — | — |
| [03](evidence/panel/03.json.gz) | C | 13 | 21.5 | 35.7 | — |
| [04](evidence/panel/04.json.gz) | D | 24 | — | — | 20.7 |
| [05](evidence/panel/05.json.gz) | B | 67 | 20.3 | 40.7 | — |
| [07](evidence/panel/07.json.gz) | A | 50 | 21.3 | 40.3 | — |
| [14](evidence/panel/14.json.gz) | A | 618 | 48.5 | — | 23.6 |
| [39](evidence/panel/39.json.gz) | C | 117 | 36.0 | 24.9 | 22.0 |

![Time from release. Trial 05 returned at 18.84 ms and validated at 20.30 ms. Trial 14 entered the call at 22.97 ms, already beyond the 20 ms deadline.](deadlines.svg)

The dark segment spans the controller call. The dot marks receiver
validation. Thread CPU measures the worker's execution within the call.
The difference between elapsed time and thread CPU does not identify
the cause of the delay.

Trial 00 began computation 0.9 ms after release 134 and returned at
496.7 ms. The worker reported 3.7 ms of thread CPU during that call.
In trial 05 the worker returned at 18.8 ms on release 67 and the
receiver validated at 20.3 ms. In trial 14 the queued job at 618 left
the queue before its deadline but entered computation at 23.0 ms.
A faster solve alone could not have made that last job timely.
