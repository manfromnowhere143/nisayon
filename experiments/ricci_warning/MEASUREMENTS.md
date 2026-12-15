# When did a different command reach the simulated joints?

N125 · Measured development · 15 December 2026

The [serial comparison](DEV.md) used the existing pending dispatcher,
worker process, digest exchange and 20 ms receiver. The driver integrated
ten 2 ms MuJoCo steps per control period. I held the specified reply
until at least 22 ms. No archive load or extra worker ran. Order rotated
by one position per block. Each original run paid for the same observation
tap and timing records as the two alternatives. There is no estimate
here of overhead relative to an uninstrumented deployment.

## All attempts in execution order

The immediate rule arms Seat as soon as the miss is known. Simple
checks tilt, angular speed and load once at transfer. Effect is the
first job that used a changed target. Job numbers start at zero.
The last column identifies the whole service outcome, with interval
counts for the unfinished attempts.

| Record | Controller and block | Rule | Request | Effect | Outcome |
| ---: | --- | --- | ---: | ---: | --- |
| 00 | D2 | Original | — | — | Fall after 476 |
| 01 | D2 | Immediate | 326 | 382 | Complete |
| 02 | D2 | Simple | 382 | 382 | Complete |
| 03 | D5 | Immediate | 32 | 366 | Complete |
| 04 | D5 | Simple | 366 | 366 | Complete |
| 05 | D5 | Original | — | — | Fall after 462 |
| 06 | A2 | Simple | — | — | Unresolved after 340 |
| 07 | A2 | Original | — | — | Unresolved after 39 |
| 08 | A2 | Immediate | 326 | 366 | Unresolved after 378 |

All six D histories matched their controlled counterparts. Within
each block, sensor history, estimate, incoming numerical state and
physical motion agreed through the input to the first changed solve.
In block 2 the miss was visible at 326, **1.12 s** before the first
changed command. In block 5 the corresponding gap was **6.68 s**.
The earlier request had to wait for landing. The two methods produced
identical motion through inspection in each pair.

The first differing applied commands were at 383 and 367. The
first changed observations reached the controller at 384 and 368.
The original D2 run violated joint, tilt, drift and fall limits at
samples 466, 467, 474 and 476. D5 violated tilt, joint, drift and fall
at 449, 453, 456 and 462. The four completions passed every check.
See the [per-service record](evidence/development.json) and
[raw worker packets](evidence/measured/index.json).

## Budget for the first altered target

Times in ms from the job's scheduled origin, except the observer column
in µs. Observer time covers dispatch bookkeeping, reading the sample
and issuing any request. The whole command path includes reference
generation, estimation, construction, solve, checks, encoding, delivery
and receiver validation. Availability includes the feedback path.
Application is the subsequent latch. These are host timestamps.

| Record | Job | Observer µs | Worker entry | Return | Validated | Available | Latched |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 01 | 382 | 7.63 | 2.487 | 5.441 | 5.595 | 6.463 | 21.678 |
| 02 | 382 | 11.42 | 2.376 | 5.496 | 5.662 | 6.086 | 21.192 |
| 03 | 366 | 7.58 | 1.266 | 4.967 | 5.144 | 5.645 | 21.659 |
| 04 | 366 | 12.79 | 2.361 | 6.057 | 6.457 | 6.680 | 21.754 |
| 08 | 366 | 10.42 | 1.710 | 8.884 | 9.284 | 9.486 | 21.517 |

The observation is already 4 ms old on the simulation clock at
dispatch opportunity. The command changes the simulated input one
20 ms interval later. A host latch time above 20 ms is expected.
Validation decides admission. These timestamps cannot measure a
physical motor response.

## Why the OSQP comparison stopped

Each run stopped on three consecutive fallbacks. The last three
opportunities were different in every case.

| Record | First | Second | Third |
| ---: | --- | --- | --- |
| 06 | 337 validated at 32.403 ms | 338 at 21.704 ms | 339 at 27.628 ms |
| 07 | 36 validated at 43.523 ms | 37 no start | 38 at 23.593 ms |
| 08 | 375 no start | 376 no start | 377 no start |

In 07 the original controller never reached the planned loss at 325.
The first different selection between this run and either alternative
was at 36. In 06 the controller recognized the miss at 325 but never
reached the transfer check. In 08 two numerical vetoes at 346 and 352
preceded the changed target. The action was selected and reached the
drive. A subsequent interruption ended the run. With no matched
complete original, that request cannot be classified as unnecessary.
The timestamps localize the losses. A separate maintenance log
records storage work on the shared host from 15:59 to 16:16 UTC.
The [paced run](evidence/costs.json) occupied 16:11–16:13 UTC.
There was no resource isolation or matched idle-host comparison.
The cause of those losses remains unknown.

Across 4,895 opportunities the worker started 4,891 jobs. The 28
fallbacks comprise 13 late replies, four missed starts and 11 timely
vetoes. Nine vetoes were startup packets with both missing sensor and
infeasibility flags. Two further vetoes were numerical. The observer
accounted for 41.48 ms summed over all jobs. Median per-service
validation age was 5.83 ms, availability 6.26 ms, each calculated
from nine within-run medians. Raw packets preserve tails and overruns.

## Decision and uncertainty

On two resolved D pairs the single check gained two completions over
unchanged D and zero over immediate. On the one A reset all three
attempts were unresolved. The paired completion difference on that
reset could still be −1, 0 or +1 against either comparator. Counting
three stops as a tie would obscure the missing comparison.

Only two distinct resets appear in this measured study. D and A share
block 2. Neither intervals nor different controller histories provide
independent trials. The three A attempts also came last, so incidental
timing conditions may differ across controllers. No population effect
or benefit over retained A follows. [Development ended here](DEV.md).
The two unresolved A services in [N124](../ricci_recovery/MEASUREMENTS.md#seven-unresolved-stops)
remain separate observations.
