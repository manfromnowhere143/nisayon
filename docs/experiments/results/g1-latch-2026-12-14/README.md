# What was lost inside a 20 ms command?

14 December 2026 · G1 in MuJoCo · Development conditions

I asked whether a command record and three exact time summaries of
the drive could establish the outcome of a tray task. **They could
not.** In the 220 g simulation, two interruptions left the same
summary. One ended in a fall. The other completed the task, parked both
hands and reached inspection height. The difference survived both
finer integrations of that interval. A second apparent example did not.

![The two pairs and their outcomes at three local integration steps](drive.svg)

I next asked [how accurately a reading must be timed](../g1-observation-2026-12-14/README.md)
to distinguish these outcomes. That follow-up keeps this study's
2 ms labels separate from both finer integrations. Its [installed
reader](../../../../examples/qualification/g1_observation/README.md)
can return the two histories when one record still fits both.

## Recompute the comparison

From the source root, with Python 3.12 and uv, run

```sh
uv run --frozen python -m examples.qualification.g1_latch.review
uv run --frozen python -m examples.qualification.g1_latch.measurement
```

The first command checks 60 simulations and 459,500 native integration
steps. Use `--full` for the four reconstructed reports. The second
command needs no simulator or trial data. It checks every binary drive
history and every smaller observation schedule under the stated model.
The [example](../../../../examples/qualification/g1_latch/README.md)
includes acquisition, export and an incomplete observation case.

I fixed the [original comparison](DECISION.md) before the first two
frames. I chose the [neighboring intervals](CHALLENGE.md) after seeing
the falls, then specified the [resolution test](RESOLUTION.md) after
seeing the repeats. These are linked checks of exposed conditions.
I made no change to the controller or acceptance rule.

## What the receiver could not tell me

The [preceding study](../actuator-receipt-2026-12-14/OUTAGE.md)
asked when the receiver could prepare a fallback. In the new runs
I kept the simulated command and selectively disabled the common motor
group. Every intervention started from reset and recomputed all future
contacts, sensing and actions. I imposed the recorded service schedule
on the simulated clock. The policy had no access to the fault flag.

Each held command covers ten 2 ms slots numbered 0 through 9.
The first and last stayed powered. I compared every pair of interior
loss patterns with the same number of lost slots, sum of lost indices
and sum of squared indices. [The construction](DECISION.md) makes
actuator impulse and its first two time moments match within a pair.
The three sums do not constrain contact forces or the resulting state.

The original signals, held torque and state agreed up to the intervention.
All 18 paired comparisons reached different states immediately afterward.
Only two pairs disagreed on the task. The [task reader](../../../../src/nisayon/engine/contact_rules.py)
checks lift, clearance, progress, setdown, limits, release, parking and
inspection from the signals. A fall is recorded when pelvis height falls
below 0.45 m. A full run has 800 intervals. Fall numbers are sample
indices, with the initial observation at zero.

| Trials | Lost slots, left | Lost slots, right | Exact sums | 180 g at 531 | 220 g at 333 |
| --- | --- | --- | --- | --- | --- |
| 1, 2 | 1 5 6 | 2 3 7 | 3, 12, 62 | Both complete | Both complete |
| 3, 4 | 2 6 7 | 3 4 8 | 3, 15, 89 | Both complete | Both complete |
| 5, 6 | 1 4 5 6 | 2 3 4 7 | 4, 16, 78 | Both complete | Both complete |
| 7, 8 | 1 2 6 7 | 1 3 4 8 | 4, 16, 90 | Both complete | Both complete |
| 9, 10 | 1 4 6 7 | 2 3 5 8 | 4, 18, 102 | Both complete | Both complete |
| 11, 12 | 2 5 6 7 | 3 4 5 8 | 4, 20, 114 | Both complete | Both complete |
| 13, 14 | 1 5 6 8 | 2 3 7 8 | 4, 20, 126 | Both complete | Both complete |
| 15, 16 | 1 2 5 6 7 | 1 3 4 5 8 | 5, 21, 115 | Both complete | Fall 454 / complete |
| 17, 18 | 1 4 5 6 8 | 2 3 4 7 8 | 5, 24, 142 | Both complete | Fall 435 / complete |

Trial 0 reproduced each intact parent. The 180 g case applied the
temporary torque from 530 at 531. The 220 g case applied the accepted
numerical retry from 332 at 333 while the sender was occupied. The
histories differ in load, contact, control and timing. Comparing
them cannot isolate payload as the cause. Even a common outcome can
hide a cost difference. At 220 g, trial 9 needed a further numerical
retry at 382 and trial 10 did not.

## Try to remove the difference

Reversing trial 15's loss pattern gives 18. Reversing 16 gives 17.
I treat these pairs as related examples. I repeated all four from an
installed wheel outside the checkout. All four matched on drive,
commands, sensor and state histories, numerical decisions and task.
The measured policy and secondary solver times changed in all four.

| 220 g test | Intact | 15 | 16 | 17 | 18 |
| --- | --- | --- | --- | --- | --- |
| 333, 2 ms | Complete | Fall 454 | Complete | Fall 435 | Complete |
| Installed repeat at 333 | Original reference | Fall 454 | Complete | Fall 435 | Complete |
| One interval earlier, 332 | Original reference | Complete | Complete | Complete | Complete |
| One interval later, 334 | Original reference | Complete | Complete | Complete | Complete |
| 333, local 1 ms | Complete | Fall 479 | Complete | Complete | Complete |
| 333, local 0.5 ms | Complete | Fall 473 | Complete | Complete | Complete |

The neighboring controls change both state and held torque. Neither
the interruption pattern alone nor its length predicts a fall. Finer
integration changed only the numerical step inside interval 333. Sensor
sampling stayed at 2 ms and control at 20 ms. Every fine step records its
own time, requested command, group status and generalized actuator force.
The reader checks those observations against the whole 2 ms slot.

In trial 15 the first violation moved from joint excursion at 443 to
tilt at 468 and then joint excursion at 462. The fall time was also
sensitive to resolution. The discrete outcome survived this **local**
check. I have no evidence of global numerical convergence or of a
physical failure. Trial 17 is a warning against taking even the
qualitative decision for granted.

## What to retain

The decision in question uses the record through the affected hold.
Later task observations, when available, can directly establish the
outcome. A supplied task table must apply to the same reset, command,
plant, solver settings and future policy. A missing or disagreeing
label prevents a common verdict. No label was inferred for an unrun
history.

* With the endpoints powered, there are 256 masks. A boundary-only
  record cannot distinguish them. Three exact sums give 247 classes,
  with 238 singletons and nine pairs. The longest outage adds no
  distinction. Counting separate outages gives 251 classes. That count
  separates both observed splits but leaves five pairs unidentified.
  I chose the count comparison after seeing the original trials.
* A new binary logger can retain the eight interior bits directly.
  Fixed-width fields for the three sums already cost 4 + 6 + 8 bits.
  **I would keep the mask** for this model. The sample choices below
  are useful only if the exact summaries already exist. Neither scheme
  replaces an actual drive measurement.

| Exact summaries already known | Histories | Classes | Extra samples | One missing sample | One wrong sample |
| --- | ---: | ---: | ---: | ---: | ---: |
| Both ends known powered | 256 | 247 | 1 | 2 | 3 |
| Ends unrestricted | 1,024 | 908 | 2 | 3 | 5 |

These are minima for identifying the entire history with a fixed
schedule. With powered ends, any one of slots 2, 3, 6 or 7 separates
all nine pairs. Any two of those survive one known erasure and any
three survive one inversion. With unrestricted ends one valid schedule
for an inversion is 1, 2, 3, 4, 5. This is the ordinary
[minimum distance criterion](https://ocw.mit.edu/courses/6-02-introduction-to-eecs-ii-digital-communication-systems-fall-2012/36d01a4d59254991d9712181dd2478fa_MIT6_02F12_lec04.pdf#page=4).
Within each exact class, two masks must differ at one, two or three
selected positions respectively. The [enumerator](../../../../examples/qualification/g1_latch/measurement.py)
checks every pair, including the three-member classes when the ends
are unknown. These bounds allow no error in the summaries.

The observation problem for a task can be smaller. In the 180 g frame,
none of the nine pairs required further sensing to distinguish task
outcomes. The 220 g frame needed a distinction for two pairs.
The [engine](../../../../src/nisayon/engine/actuation.py) can also
retain both possibilities when a single questionable reading would
turn a fall into apparent support.

## Cost and evidence

| Frame | Runs | Native steps | Acquisition s | Trial CPU s | Host misses | Export / review s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Recovery](recovery.nisayon.zip) | 19 | 152,000 | 137.72 | 133.65 | 1 | 3.08 / 2.18 |
| [Retry](retry.nisayon.zip) | 19 | 144,890 | 129.17 | 124.85 | 1 | 2.87 / 2.09 |
| [Repeat and neighbors](neighbors.nisayon.zip) | 12 | 88,890 | 79.06 | 76.52 | 0 | 1.88 / 1.50 |
| [Local refinement](resolution.nisayon.zip) | 10 | 73,720 | 68.98 | 65.19 | 6 | 1.86 / 1.37 |

The acquisition clock covers enrollment through recording the last
trial. It excludes interpreter startup and environment setup. Trial CPU
overlaps wall time. The export figures cover building and checking the
four retained packets. An export requested while the last neighbor was
still in flight failed on its missing result and produced no packet.
I exported the completed folder without repeating a trial. The imposed
service schedule determines simulated availability. Host overruns are
retained separately. These measurements give no target deadline, human
effort or physical cost estimate.

I used macOS 14.4 on Apple M1 Pro, CPython 3.12.13, MuJoCo 3.3.2,
OSQP 1.0.4 and PIQP 0.8.1 with the [locked environment](../../../../experiments/ricci_numerics04/native/uv.lock)
and [G1 model reference](../../../../experiments/ricci_brain01/reference.json).
The installed repeats used the acquisition revision before I added
bounded sample errors to the offline reader. The final wheel changed
only that engine file and package metadata. The clean review below
used the final wheel.

The [acquisition](../../../../examples/qualification/g1_latch/run.py),
[repeat](../../../../examples/qualification/g1_latch/challenge.py) and
[refinement](../../../../examples/qualification/g1_latch/resolution.py)
have separate source pins in the [reader](../../../../examples/qualification/g1_latch/review.py).
The reader also binds the preceding service and control records.
A clean reader without simulator, numerical solvers or acquisition
modules rebuilt the 207,971-byte `--full` output in 7.36 s on this host.
Its SHA-256 is
`4e8065663698024fb70e11718f2ddf9374e674b51d8d426baa1e96774b4dab2b`.

The reader trusts the simulator, model, recorded signals, state digests
and clock capture. It checks consistency and recomputes predicates.
It does not re-integrate the dynamics. The observed quantity is the
generalized actuator contribution on the direct joint coordinates.
A partial drive, current limiter, common sensor outage, unknown clock
offset or different transmission needs its own model. The next test
needs an independent observation of application throughout the hold.
No physical apparatus, admission or fresh confirmation was involved.
