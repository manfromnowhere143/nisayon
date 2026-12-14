# The changed controller lifted higher. Could it finish the next operation?

14 December 2026 · [Run the example](../../../../examples/qualification/contact_transition/README.md) ·
[Decision before the search](DECISION.md) · [Archive pins and timing](index.json) ·
[Recorded commands](runs.json) · [Local verification](verification.json)

**Fresh confirmation stayed unresolved.** I changed the simulated friction
of both G1 soles and two controller parameters. The robot lifted the tray
higher, stepped forward, put it down, withdrew its hands and reached the
inspection height on both development resets. On the second reserved
reset the supervisor stopped at **6.66 s** with both fixtures attached.
The last development acceptance still identifies a recipe. It cannot tell
me that the tray was supported or the machine was ready to work again.

I found a different failure after moving the station reference. The set
of available commands could handle more measurement error, yet the rule
for choosing one of them lost support. That distinction led to an
[executable margin calculation](#a-wider-range-can-still-lose-a-frozen-rule).

## Check the evidence

```sh
uv run --frozen python -m examples.qualification.contact_transition.review --full
```

The [study reader](../../../../examples/qualification/contact_transition/review.py) checks the index identity,
all eight archives and the relation between them. The [installed reader](../../../../src/nisayon/engine/contact_review.py)
also reads a single campaign without the example or simulator. Use the
following command with the current source wheel and the [live archive](live.nisayon.zip).

```sh
python -m nisayon.engine.contact_review live.nisayon.zip \
  --checkpoint d10b6a8e7252773156a7707f3671e8377b956ec9637c32cb30252d8588350a42
```

The review returned 227 trajectories or retained prefixes, including
early terminations, plus one interrupted native start. The reader recomputes
the comparisons from sampled signals. It trusts the simulator, geometric
extraction, contact reporting, action and state digests, observed costs
and complete enrollment relative to a checkpoint kept elsewhere. It cannot
recognize a different hidden study or authenticate a physical sensor.

## What ran

I used the [Brain 01 scene](../../../../experiments/ricci_brain01/ricci_brain/model.py)
and pinned Unitree G1 assets from MuJoCo Menagerie. This model includes
a prescribed grasp, wrist fixtures, a support, a sliding load held by a
constraint and an excluded wrist-to-tray collision pair on each side.
The robot does not acquire a grasp. It releases the fixtures during the
task. The dynamics instantiate a new pair of sole contact coefficients
on each trial. No shape, mass distribution or topology changes. No
installation action is simulated. This is contact and controller
co-adaptation in a reference G1 simulation.

The [adapter](../../../../examples/qualification/contact_transition/native.py) checks the pinned source, all
eight installed sole parameters and effective contact coefficients.
[MuJoCo's priority rule](https://mujoco.readthedocs.io/en/3.3.2/modeling.html#contact-parameters)
matters here. A value in a configuration file can differ from the value
used at contact. The policy receives delayed transducer packets. The
contact estimator, whole-body inverse dynamics, torque supervisor and
command queue stay live throughout each trial. The controller's
axis-wise force bound is a design parameter, distinct from the plant's
coefficient. The adapted slope is 0.7 times the nominal contact coefficient.
That does not identify real material properties.

I use the original [task thresholds](../../../../experiments/ricci_brain01/protocol.json).
Each command covers ten 2 ms physics steps. The previous command acts during
the modeled 20 ms delivery interval. A separate state copy supplies
measurements at 50 Hz. The [reader](../../../../src/nisayon/engine/contact_rules.py)
derives lift, step, dwell, support, balance, fall, penetration, torque and
joint checks and compares its task result with the original evaluator.
It checks the released stationary tray and those constraints through
16 s. Both palm sites must clear 50 mm during the last 200 ms of parking,
then stay within 8 mm of the 30 mm inspection height during the last
200 ms of approach. Distances refer to the original tray rest plane.
These are sampled predicates. There is no claim about intersample peaks,
clearance of a whole hand, stopping on hardware or recovery during downtime.

## Four combinations before selection

Each cell below counts completed task **and** service sequences out of two
exposed resets. A physical-only change can retain the task without
improving it. The separate admission decision requires an increase in
sustained lift of at least 5 mm in each pair. The original controller
uses a 60 mm lift and a 0.42 cone slope. The new controller uses a 70 mm
lift. Original friction is 0.60.

| Proposed friction | Original pair | Only contact | Only controller | Joint | Joint decision |
| ---: | ---: | ---: | ---: | ---: | --- |
| 0.20 | 2 | 0 | 2 | 0 | Rejected, both fell |
| 0.35 | 2 | 2 | 2 | 0 | Rejected, both fell at tick 464 |
| 0.50 | 2 | 2 | 2 | 2 | Supported in development |
| 0.60 | 2 | 2 | 2 | 2 | Supported with software alone |
| 0.80 | 2 | 2 | 2 | 1 | Unresolved, one guard exit at tick 445 |

At **0.35** neither separate test predicted the joint failure. I ran the
two remaining combinations of controller edits on the changed contact.
Changing the cone alone led to two falls. Changing the lift alone completed
one condition and violated a joint limit on the other. These are observed
interactions in this finite model. They do not establish the internal cause.

The [fixed campaign](fixed.nisayon.zip) also kept six controls. With the
20 mm park command both trials gained more than 9.7 mm of lift and failed
parking. With 400 ms of registration overhead the simulated motion could
finish, but a 3,200 ms extension budget left 200 ms too little for the
next operation. The late case is a resource calculation on a measured
trajectory. An interrupted installation, missing datum and lost common
carrier remained unresolved. An unregistered mapping was invalid. These
are declared commissioning cases. They do not measure a laboratory procedure.

## Live history and fresh conditions

The [live run](live.nisayon.zip) started again. The policy could use only
its ordinary sensors. Its world, estimator, contact anchors, queue and
supervisor persisted across each task, withdrawal and approach. Each
new trial started from the declared reset.

| Entry | Measured consequence | Decision |
| --- | --- | --- |
| Original | 46.45 and 43.69 mm sustained lift, both complete | Development baseline established |
| 0.50 contact, 0.35 cone, 70 mm lift | Gains 9.92 and 9.80 mm. Minimum parked heights 57.66 and 57.29 mm | Development parent advanced |
| Same contact, 80 mm lift | One joint violation at tick 457 and fall at 470. Second reset completed with a further 9.70 mm | Rejected, parent stayed at 70 mm |
| Confirm the 70 mm parent | 180 g gained 9.91 mm and completed. At 220 g the original completed and the candidate stopped at tick 333 | Unresolved |

On the 180 g reset both hands remained at least 57.38 mm above the
datum in the parking window. The largest inspection error was 3.93 mm.
At 220 g there was no such window. An unknown future is neither a
successful recovery nor an observed fall. The original and immediate
predecessor coincided at confirmation. I charged both runs.
The controller-only development option gained 9.79 and 9.72 mm.
These data do not justify buying different soles.

In the [worker-loss control](interruption.nisayon.zip) I killed a native
worker after 300 steps, observed an uncompleted start and started one
whole trial again. The worker ran for 1.29 wall seconds including startup.
Inspection and retry took 7.64 s. After another modeled interruption during
commissioning the accepted recipe still had friction 0.60. The installation
estimate contained both 0.50 and 0.60. No receipt asserted restoration.
There is no physical operation in this experiment.

## Matched costs and decisions

[Conventional evidence](scripts.nisayon.zip) retains both scripts' starts,
measurements and costs. Equal arrays share storage only after acquisition.
The [comparison](../../../../examples/qualification/contact_transition/comparison.py) matches full state and
action digests and every required measurement by condition, cell and
proposal. It derives the conventional votes separately using the common
task assessment. These are implementations of ordinary engineering
practice. They do not execute a published research controller.

| Fixed stream | Returned trials | Reused assignments | Acquisition and orchestration, s | Native CPU, s | Decision disagreements |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full rerun | 58 | 0 | 387.36 | 377.68 | 0 |
| Exact-input script | 30 | 28 | 190.47 | 185.62 | 0 |
| Earlier slider writer | Unsupported | — | — | — | — |
| G1 campaign | 30 | 28 | 203.92 | 187.64 | 0 |

There were 12 entries including the root. Two of eleven alternatives
qualified in development, four were rejected, four remained unresolved
and one was invalid. Relative to the full finite assessment, neither
working decision rule missed a supported opportunity or admitted a
rejected entry. Unresolved and invalid cases do not have truth labels.
The 28 reused assignments include repeated diagnostic cells. No reuse
was allowed for a live change or terminal confirmation.

The script and engine tied on acquisitions. The script was faster on
this machine. Times are single observations with overlapping processes.
Their scopes differ. The conventional scripts retained and checked each
trial, with votes recomputed during their joint export and review
(1.97 and 0.97 s). The campaign recorded admission decisions during
execution and spent 0.017 s declaring, 0.86 s exporting and 0.44 s reviewing.
The live sequence took 160.51 s including selection, export and review.
The comparative costs do not establish lower owner effort.

| Native work inside each arm, s | Setup and reset | Tray | Park | Approach | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 14.68 | 306.03 | 32.50 | 32.36 | 385.59 |
| Exact-input script | 7.84 | 152.36 | 14.55 | 14.76 | 189.51 |
| Campaign screen | 8.32 | 153.98 | 15.00 | 14.79 | 192.09 |
| Live succession | 6.12 | 123.88 | 13.13 | 13.16 | 156.29 |

These times are nested in execution. Native setup includes construction and
warming. Task time includes sensor and evaluator work. See `accounting`
in the full review for per-study guard ticks, timing misses, 170,005
completed control intervals and per-phase costs. The 227 returned attempts
used about 1,454 process CPU seconds. The interrupted start, initial
feasibility checks and separate installation checks are outside that sum.
No selector training or paid compute ran. Physical cost, human effort,
complete integration cost and model billing are unknown.

## A wider range can still lose a frozen rule

I asked how accurately a replacement station must report its requested
height. It affects the choice of final command only. I executed each
command from time zero and checked identical prefixes through parking.
Given a target in 18–42 mm, the dispatch may observe one bounded reading.
It cannot see the true target or choose a different command for each
hidden reset. The [interval derivation](REFERENCE.md) yields either an
executable policy or a common reading where no command works.

| Measured design | [Development](station.nisayon.zip) | [Second panel](transfer.nisayon.zip) | [Third panel](challenge.nisayon.zip) |
| --- | ---: | ---: | ---: |
| Contact and controller | 4.0585 mm | 4.1300 mm | 4.0690 mm |
| Controller only | 4.0855 mm | 4.1225 mm | 4.1040 mm |

These are largest admissible reading errors for a newly computed policy
within each panel. The half-micrometre arithmetic follows from closed
intervals rounded outward to whole micrometres. It is not a claim about
instrument resolution. A 21 mm unknown direct offset failed. A modeled
simultaneous reference with a shared additive bias left 2 mm of error and
worked in development. Changing the datum voided that cancellation.
A 1 mm external fixture worked if supplied on time. For the narrower
29–31 mm range one command served both resets without a reading.

The [frozen transfer prediction](TRANSFER.md) failed for the software design.
A reading of 27.688 mm with 1 mm error allowed a target of 28.688 mm.
The selected command's measured interval now ended at 28.679 mm.
That 9 µm miss is a counterexample to transfer of the old dispatch despite
an increase in the best attainable radius. The paired-reference rule also
missed. The joint design retained both rules on this panel.

I then [reserved room for interval motion](MARGIN.md) instead of assigning
every eligible reading to the first command. At 2 mm measurement error
the greatest uniform inward shifts supported by the development intervals
were 2.0585 mm and 2.0855 mm respectively. A separate endpoint and open-cell
enumeration agreed. On the third panel **both dispatch rules passed** for
both designs at 1 and 2 mm. The two rules made the same pass decisions on
the new conditions. No fourth panel was chosen. The bounds are
conditional on this action list, reset frame, target model and available
support. They do not establish future reliability.

### Remaining margin after the third panel

![Uniform inward motion tolerated by the two frozen dispatch rules on both designs](margin.svg)

I measured the remaining interval margin **after** observing that tie.
For each command I took every target compatible with its assigned readings.
The smallest distance from that set to either edge of its new measured
interval gives the greatest common inward movement the frozen rule
can absorb. With a 2 mm reading error the joint design retained 0.104 mm
under the original rule and 1.9685 mm with margin reserved. The software
design retained 0.060 and 2.0545 mm. These numbers describe a conservative
interval calculation on the same data. No additional target was physically
moved, and no extra task success was observed. The [calculation](../../../../examples/qualification/contact_transition/transfer.py)
reports these distances in half-micrometres under `margin_challenge`.

## Why the supervisor stopped

The [diagnostic](GUARD.md) reproduced the original paths. At ticks
330–332 the solver reported `solved`. The controller measured normalized
row violations 3.03, 2.71 and 2.61 against a limit of 1. The supervisor
refused three consecutive updates. The original-material software option
also stopped, on the other exposed reset. It cannot be certified as a
substitute from the development screen.

The [diagnostic archive](guard.nisayon.zip) retains the constraint matrix,
bounds and primal points for four retries. The [numerical reader](../../../../examples/qualification/contact_transition/guard_review.py)
recomputes row errors, checks problem and warm-start identities and matches
the interrupted state and action prefixes. Objective and warm-start
digests, supervisor input capture and simulator state extraction remain
trusted. This is a row check, with no claim of optimality.

* One strict second solve under the fixed clock recovered both tasks,
  parking and inspection. Six nontriggering controls retained identical
  trajectories. The two policy calls took 42.26 and 34.18 ms on the host.
* The [bounded alternative](DEADLINE.md) charged the measured intervention.
  It took 28.63 and 15.53 ms. Both reached the iteration cap. The unchanged
  supervisor admitted neither, even though each normalized row error fell
  below 1. The earlier unresolved confirmation stands.

The next useful test is a predeclared solver and delivery budget on a
measured target runtime, including state evolution during late commands.
Keep the two censored inputs as regression checks and obtain new conditions
before any new claim. The [supervised pad packet](../../../../examples/qualification/pad_pilot/README.md)
is a separate measurement gate. No real installation, adaptive learning,
hardware recovery, safety or competitive advantage follows from this study.
