# What two clocks can establish

The [eight N122 stops](../ricci_state/MEASUREMENTS.md#eight-terminal-sequences)
ended in 24 consecutive refusals across eight trials. Three jobs missed
preparation, seven expired in the queue and fourteen ran. The deadline
passed before entry once, during the call twelve times and after return
once. The same endpoint admits several explanations.

## Known interventions

The [design and evaluator](https://github.com/manfromnowhere143/nisayon/commit/92a7ee62c8a2e3497bd6a7af7495b22b94cbcd88)
preceded the random allocation of delays. We used two previously exposed
resets. Each ran twice in reverse tracing order. All four simulations
completed setdown, withdrawal and inspection. The [reader](review.py)
verified the position and duration of every intervention. Native replay
reconstructed all 3,200 intervals under the recorded calendars.

[Plan](PLAN.md) · [Acquisition records](evidence/diagnosis/index.json) ·
[Individual diagnoses, job costs and decisions](evidence/diagnosis.json)

| Assigned case | Presented | Correct using elapsed time | Correct with thread CPU |
| --- | ---: | ---: | ---: |
| Sham | 8 | 8 | 8 |
| Driver preparation | 8 | 8 | 8 |
| Dispatch before transmission | 8 | 8 | 8 |
| Wait inside the call | 8 | 0 | 8 |
| CPU work inside the call | 8 | 0 | 8 |
| Delivery after return | 8 | 8 | 8 |

The elapsed-only rule deliberately abstains on long controller calls.
It made no incorrect positive diagnosis. Both rules abstained on the
eight additional mixtures. Removing the CPU field from each of the
48 started probe records also led to abstention. Both rules saw
durations for one release at a time. The [classifier](diagnose.py)
receives no tick, seed, trace mode, neighboring records or fault label.
The evaluator gets the labels separately. This is input separation
inside one program. It provides no security boundary.

![The closest wait and CPU workload took 32.16 and 32.04 ms. Their thread CPU times were 3.15 and 28.41 ms.](clocks.svg)

The nominal 24 ms waits often overshot. A skeptic could reasonably
ask whether absolute duration alone distinguished the workloads.
I [tested that after seeing the data](contrast.py). Give a second
comparator just the 16 wait and CPU cases and their two possible
labels. Predict each using the closest elapsed duration on the other
reset. It classified 13 of 16 correctly. The illustrated cases,
[trial 01 at 718](evidence/diagnosis/01.json.gz) and
[trial 02 at 696](evidence/diagnosis/02.json.gz), were each mistaken for
the other class. They are the closest opposite-label pair in elapsed
time. That choice is illustrative and retrospective.

## What extra tracing cost

The existing N122 records include the controller thread CPU clock.
Extra tracing adds three sets of spans and native thread identities.
It lets the reader check that every started job has a worker and
receiver span and every interval a driver span. Both diagnostic rules
can run on the standard records.

| Run | Extra spans | Driver CPU, s | Worker CPU through drain, s | Median validation age, ms | P99, ms | Late replies | Missed starts |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 00 | Off | 5.917 | 3.887 | 4.564 | 32.366 | 12 | 3 |
| 01 | On | 5.544 | 3.949 | 4.662 | 31.539 | 10 | 2 |
| 02 | On | 5.578 | 3.963 | 4.667 | 30.191 | 11 | 2 |
| 03 | Off | 5.170 | 3.899 | 4.323 | 31.230 | 10 | 2 |

Measured median validation age increased by 0.098 and 0.344 ms in
the two traced runs relative to their partners. Worker CPU also
increased in both. Driver CPU moved in opposite directions. Extra
host delays changed the actual histories. Two pairs cannot resolve
a general overhead. Acquisition including retention took 69.96 s.

The processes share a monotonic clock. Five timestamp exchanges before
each run placed zero within every offset interval. The widest interval
was under 53 µs. This checks consistency at startup. No drift bound or
thread scheduler attribution follows. Spans are drained after the run.

## The limit appears in the old evidence

I [applied the rule](terminal.py) to the original 24 terminal releases.
It found six long preparation intervals and five long calls with little
CPU relative to elapsed time. Thirteen results were unresolved.
Those records were already exposed when I chose the test.

In [trial 14](../ricci_state/evidence/panel/14.json.gz) at 618 the rule
found a large gap inside the call. **The controller entered at 22.97 ms.**
The deadline had passed before that gap began. Removing it could not
make that particular call timely at its recorded start. This example
separates a recognizable timing pattern from a useful intervention.
The original causes remain open.
