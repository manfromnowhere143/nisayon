# What the receiver clock measured

The [frozen plan](PLAN.md) and [assignment order](evidence/measured/plan.json)
cover 45 separately started simulations on three exposed resets. The
public design commit is `b1b0cb28f2bb3312a6f9cd6daf5c3a870916554d`.
Each session has one reset and all 15 combinations. Every route occupies
each position once within a given challenge across the three sessions.
Session, reset and changing host conditions remain intertwined.

## Check the denominator first

The [assessment](evidence/assessment.json) contains all starts, 45
route pairs and the first differences on each common prefix. It reports
the 20 ms decision and the task verdict separately. There were 31 task
completions, of which 14 depended on at least one late backup. Another
14 attempts stopped at three consecutive refusals. Every stop is
unresolved. The original evaluator recorded no fall or other task
violation. An interrupted trajectory supplies no result beyond its stop.

Every entry below counts attempts. **Ready** uses only those that reached
the designated job. **Task** includes simulations that had to wait.
**Both** requires completion with a command ready on all 800 releases.

| Condition | Route | Ready / reached | Task / assigned | Both / assigned |
|---|---|---:|---:|---:|
| Ordinary | Inline | 2/2 | 2/3 | 2/3 |
| Ordinary | Relay | 2/2 | 2/3 | 2/3 |
| Ordinary | Direct | 3/3 | 2/3 | 1/3 |
| Worker ≥ 22 ms | Inline | 2/2 | 2/3 | 2/3 |
| Worker ≥ 22 ms | Relay | 2/2 | 2/3 | 2/3 |
| Worker ≥ 22 ms | Direct | 3/3 | 1/3 | 1/3 |
| Driver ≥ 19 ms | Inline | 1/3 | 2/3 | 1/3 |
| Driver ≥ 19 ms | Relay | 0/3 | 2/3 | 0/3 |
| Driver ≥ 19 ms | Direct | 3/3 | 3/3 | 3/3 |
| Driver ≥ 22 ms | Inline | 0/3 | 3/3 | 0/3 |
| Driver ≥ 22 ms | Relay | 0/3 | 2/3 | 0/3 |
| Driver ≥ 22 ms | Direct | 3/3 | 3/3 | 3/3 |
| Source ≥ 22 ms | Inline | 0/2 | 1/3 | 0/3 |
| Source ≥ 22 ms | Relay | 0/3 | 2/3 | 0/3 |
| Source ≥ 22 ms | Direct | 0/3 | 2/3 | 0/3 |

Trials 22 and 25–28 ended before job 325. Trial 22 had empty slots
at 136 and 137 and stopped after 138. Calling it a failed response to
the withheld input at 325 would attribute an effect to an event it
never experienced.

## Pair the attempts by reset

For each comparison the entries show wins / losses for direct. The
remaining assignments out of three are ties on that binary endpoint.
A tie at zero includes unresolved services. The range is the net change
in **Both** with each of the three resets removed in turn.

| Challenge | Against | Common prefix | Task | Both | Net with two resets |
|---|---|---:|---:|---:|---:|
| Ordinary | Inline | 2 | 1 / 1 | 0 / 1 | −1 to 0 |
| Ordinary | Relay | 2 | 1 / 1 | 0 / 1 | −1 to 0 |
| Worker ≥ 22 ms | Inline | 2 | 1 / 2 | 1 / 2 | −2 to 0 |
| Worker ≥ 22 ms | Relay | 2 | 1 / 2 | 1 / 2 | −2 to 0 |
| Driver ≥ 19 ms | Inline | 2 | 1 / 0 | 2 / 0 | 1 to 2 |
| Driver ≥ 19 ms | Relay | 2 | 1 / 0 | 3 / 0 | 2 to 2 |
| Driver ≥ 22 ms | Inline | 3 | 0 / 0 | 3 / 0 | 2 to 2 |
| Driver ≥ 22 ms | Relay | 3 | 1 / 0 | 3 / 0 | 2 to 2 |
| Source ≥ 22 ms | Inline | 2 | 1 / 0 | 0 / 0 | 0 to 0 |
| Source ≥ 22 ms | Relay | 3 | 0 / 0 | 0 / 0 | 0 to 0 |

Relay gained no joint passes over inline. It lost one under the
19 ms driver hold. Moving the calculation alone left both routes
dependent on the driver's read. Of all 45 pairs, 34 shared the
required history through the challenged observation and currently
applied input. All nine driver ≥ 22 ms pairs did. Neither later
host load nor the later command history is forced equal. The table
keeps unmatched cases. Its counts do not estimate population rates.

## Read the timestamps

All times below are milliseconds since the designated release on the
host's monotonic clock. Each number is rounded once from nanoseconds.

| Reset | Job | Inline backup | Relay backup | Direct backup | Driver read on direct | Next latch on direct |
|---|---:|---:|---:|---:|---:|---:|
| 2 | 325 | 30.475 | 24.774 | 2.215 | 31.151 | 21.790 |
| 5 | 31 | 27.617 | 27.585 | 0.615 | 27.028 | 20.235 |
| 7 | 31 | 27.448 | 32.637 | 2.149 | 31.886 | 21.585 |

The driver was held to at least 22 ms. Inline and relay therefore
miss by construction. In each direct trial the backup was published
and the next simulated interval began before the driver's read.
Every recorded next latch in the panel followed the release deadline.
No final selection has a subsequent latch. A joint pass tests
**availability** at the receiver. Nothing measured device output.

In the 19 ms condition only two of the nine reads actually began
by 20 ms. Inline trial 37 read at 19.112 and published at 19.675.
Direct trial 2 read at 19.186 with the backup already published at
0.835. None of the three relay reads began on time. That comparison
cannot isolate the cost of the final millisecond of arithmetic.

## Where time was spent

Each cell gives the median of the 15 within-attempt medians in ms.
A short attempt gets the same weight as a complete one. Per-attempt
sample counts, nearest-rank percentiles and extrema are in the
[clock records](evidence/assessment.json). Missing calls do not
contribute a zero duration.

| Interval or offset | Inline | Relay | Direct |
|---|---:|---:|---:|
| Source release from scheduled start | 0.499 | 1.655 | 0.507 |
| Driver round trip including serialization | 0.705 | 0.722 | 0.747 |
| Backup calculation | 0.013 | 0.036 | 0.033 |
| Backup published from scheduled start | 1.513 | 2.745 | 0.644 |
| Controller entry to return | 3.219 | 3.263 | 3.342 |
| Worker validation from scheduled start | 5.420 | 6.488 | 5.733 |
| Worker available again from scheduled start | 6.137 | 6.854 | 6.160 |
| Next latch after the edge | 0.161 | 1.468 | 0.163 |

Inline calculation brackets the damping operation after the driver
checks the input. The local routes include checking the sample again.
Publication includes copying and hashing the complete torque vector
and taking the slot lock. The paths overlap. These columns cannot be
summed to infer latency. Host timing varies across trials, including
before the point where the routes diverge.

Across 29,084 releases, 28,875 worker commands were admitted. The other
209 comprise 60 jobs never submitted, two expired in the queue, 53 late
validations and 94 timely vetoes. Of those vetoes, 45 were the initial
missing observation with the infeasible flag and 49 carried the
infeasible flag alone. The receiver selected the startup seed 45 times
and a timely backup 112 times. There were 52 empty slots. Only 19 were
at the assigned delayed release. In 23 of the 52 the preceding selection
had already carried the simulator past the next deadline. The
[reader](reader.py) reports the first observed timestamp across the
edge on each path. It cannot locate a scheduler or hardware cause.

The 45 simulations used 644.03 s from setup through drain on the
experiment clock. Summed process CPU times were 206.54 s in the parent,
12.40 s in the observation drivers and 146.45 s in the workers. The
97.91 s of control-thread CPU are already inside the worker total.
Driver and worker readings include process startup. These sums exclude
preflight and evidence compression. Native reconstruction used 97.66 s
elapsed and 273.72 s of child CPU. The nine controlled branches used
64.80 s elapsed and 64.04 s of process CPU. Their costs are separate
from acquisition.

## Interruption record

The first storage check found 61,735,694,336 free bytes. All 76
preflight samples are retained. Each start met the battery, idle
and warning checks. The lowest recorded free space before a trial was
61,057,159,168 bytes. This tells us little about interference later
in a service.

The laptop slept during the second session. [Power records and
original file times](evidence/host.json) place trials 26, 27 and 28
across sleep intervals. The file windows exceeded the corresponding
monotonic durations by approximately 1,070.248, 154.804 and 2.502 s.
The acquisition spanned about 36 min 31 s from the first start file to
the last completion file. The three runner durations sum to 970.17 s
on a clock that pauses during sleep. Their boundaries also include
preflight and setup. [How to interpret the clocks](REPRODUCE.md#the-laptop-slept-during-acquisition).

All three affected trials stopped unresolved. Excluding their file
windows leaves 31 task completions and 17 joint passes in 42 attempts.
That subset is unbalanced. No replacement, exclusion or timing
adjustment enters the decision. All six paired joint losses for direct
in ordinary and worker-delay conditions involve the other two resets.
The early shared-source stop also preceded the sleep windows.
