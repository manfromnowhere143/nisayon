# Which action survives a change in support?

These are two separate, constructed MuJoCo instruments. The first
uses a rail and a hinge. The second uses one or two translating and
pitching palms with ideal sliding digits. Both have their own simple
servos. Neither runs the G1 controller, walks, docks or climbs. The
experiments constrain questions for a future adapter. They select no
hand architecture.

## Can an ordinary move recover the reach?

The [first comparison](PLAN.md) crossed 1,728 supported assignments.
374 completed, with no change of final label on the 864 pairs of
native step sizes. The denominator includes deliberately misaligned
probes. It is not a success rate for a learned policy.

The 60 mm finger and 0.21 rad servo passed all eight combinations
of fixture error, friction and resolution at the original position
for the firmer button. The same finger and servo passed all eight
on the farther button after moving the stage 15 mm. No fixed length
handled both at zero offset. The best repositioned fixed setup and
a free choice of length each covered two jobs. There was no job left
to justify a powered extension on this menu.

On the farther job a 15 mm offset with that servo covers 60 and
70 mm fingers. A 5 mm offset covers 70 and 80 mm. No common action
covers the extremes. If a length gauge has a symmetric error bound
strictly below 10 mm and the three lengths exhaust the possibilities,
every consistent reading leaves a common action. At ±10 mm a reading
of 70 mm can mean all three. On the firmer job, 70 and 80 mm lack a
passing action even with exact identification.

For each job, let A(L) contain the actions passing every assigned
condition at length L. Intersect A over lengths consistent with the
reading. The first empty intersection is attained at the midpoint
of a shortest blocking interval, with radius half its width. Every
feasible reading selects consecutive lengths, and an interval covering
both ends must have at least that radius. [The reader](assess.py)
checks the table against the finite predictive engine and [the tests](test_study.py)
enumerate readings independently. No physical error bound is inferred.

## What holds the fixture and the pressing palm?

[The second comparison](PAIR.md) starts both palms in position.
A spring-return control must be pressed twice, with the digit back
on the floor between operations. On half the assignments the fixture
loses resistance before the second press. The palms have no horizontal
anchor. The simulation constrains lateral motion and guides the fixture.

The first controller failed **all 80 assignments**. It oscillated even
before pressing and missed the return-to-ground condition. Under the
[free-axis model](DELAY.md), the largest eigenvalue magnitude is 1.090
at the original gains, 0.875 with reduced gains and 0.878 with split
feedback. This motivated two new comparisons. Both kept the same
task limits and completed 34 of 80. The [original failures](evidence/first-failure.json.gz)
reproduced exactly. No choice of controller is promoted.

| Setup | Reduced gains | Split feedback | Mean absolute actuator work with split feedback |
| --- | ---: | ---: | ---: |
| One palm | 4/16 | 4/16 | 0.119 J |
| Fixed backstop | 8/16 | 8/16 | 0.123 J |
| Two palms, nominal clock | 6/16 | 6/16 | 0.204 J |
| Two palms, conservative wait | 8/16 | 8/16 | 0.196 J |
| Two palms, contact signal | 8/16 | 8/16 | 0.195 J |
| Contact signal and 500 N/m link | 8/16 | 12/16 | 0.203 J |
| Contact signal and 3000 N/m link | 12/16 | 16/16 | 0.209 J |
| One palm with return jaw | 16/16 | 16/16 | 0.136 J |
| Same mass with jaw contact disabled | 4/16 | 4/16 | 0.121 J |

The [return-force comparison](REACTION.md) adds 192 assignments,
including the linked conservative waits. Those two waits tied the
corresponding contact totals. The first 240 and later 192 together
give 432 rows. There were no final-label reversals at the finer step.
Each 16 includes two time resolutions and the two partner delays.
The delay has no effect in single-palm rows, leaving at most eight
different trajectories in each such row. These are repeated numerical
checks, not independent trials. Work sums absolute force times travel
on each drive at native samples, averaged across successes and failures.
It excludes conversion losses, computation, assembly, approach, coupling,
setup, disengagement and recovery outside the simulated window.

One example shows why the second press matters. With split feedback,
floor friction 0.9, a 160 ms partner delay and reduced resistance, the
solo fixture moved 19.59 mm during the second operation at 1 ms steps.
The contact-controlled pair limited that motion to 2.16 mm. Waiting
until 540 ms limited it to 2.21 mm. Both passed the 3 mm limit. Starting
at 360 ms reached the required travel but moved the fixture 6.02 mm.
The contact bit here means a reported collision at the prior sample.
It does not measure load-bearing capacity.

The return jaw assumes an unobstructed path around the fixture.
The ideal axial link has no mass or engagement time. Each supplies
a different route for opposing forces. Both results are conditional on
geometry that was given to the simulator. [Width transfer](FIT.md)
remains a plan only. No result here establishes an advantage for a
second mobile hand.

## Check the comparison

Use the [source setup](README.md#reproduce-from-source) and
`python -m experiments.ricci_research review --full --contacts` in that
environment. The [cost record](evidence/cost.json) separates the
first failure, the delayed control comparison and the final runs.
Acquisition and export took 30.12 s for the finger grid and 41.41 s
for the final 432 palm rows, excluding verification and earlier runs.
Each compressed packet retains assignments, sample summaries and
native trajectory hashes. The command reconstructs the arrays from
reset and compares every summary and digest. Use [grid.run_grid](grid.py)
or [panel.run_panel](panel.py) to retain new raw arrays separately.
