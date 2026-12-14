# How accurate must the next station reference be?

14 December 2026 · Follow-up selected after the exposed development comparison,
before executing auxiliary commands. This experiment cannot influence selection
or confirmation. The campaign still uses only the 30 mm target.

The 0.35 joint configuration fell on both development conditions even though
both individual changes completed them. The 0.50 joint configuration passed
both. Raising the commanded lift on the original soles also passed. I want
to know how much station uncertainty these last two alternatives can tolerate.
I keep the commanded lift at 70 mm in both.

## Additional experiment

The station specifies a new service height relative to the unchanged tray
rest plane. It is an external requested coordinate. It exerts no force and
does not alter the camera, plant or controller. I vary the final hand
command over 18, 24, 30, 36 and 42 mm. I execute all 20 combinations of
design, development reset and command from time zero. For each design
and reset I require exact integration-state agreement through parking.
I apply the original task, service and support checks. A censored trace
cannot certify a command. I reassess the final inspection only, keeping
the original ±8 mm tolerance. The hidden target lies in [18,42] mm.
Only its scalar reading y is available for choosing a command at the
handover. The closed-loop controller still uses its ordinary sensors.
This restriction rules out conditioning the dispatch on the reset,
history or evaluator. The task has no optical or collision predicate.

For a command with measured minimum m and maximum M over both hands,
all final samples and both resets, the full interval of targets served is
[M − 8, m + 8] mm. I round the measurements outward to whole micrometres
before forming these intervals. The uncertainty bound E is adversarial.
For every y the set [y − E, y + E] intersected with the target range
must fit inside at least one served interval. I need one executable choice
per reading. Knowing that every true height has some choice is insufficient.

This is a finite interval version of an established covering question.
Compare the [Lebesgue number lemma](https://web.math.ucsb.edu/~bigelow/books/munkres1.pdf#page=185)
for open covers and the [observation-based strategy definition](https://arxiv.org/abs/0706.2619).
I use closed intervals, inclusive inequalities and a direct check. I replace
each served interval by its valid reading interval, moving each interior
edge inward by E and extending an edge covering a domain endpoint outward
to that endpoint plus the reading error. Coverage of the full reading domain
is necessary and sufficient by the intersection test above. An interval
covering the entire target range needs no reading. The first possible gap
is set by half an overlap, or half a width if a bridge disappears. I will
use integer arithmetic in half-micrometre units, check the limiting value
and exhibit a failing common reading immediately beyond it. A separate
conventional check enumerates all changes of the feasible action set
and tests every boundary and open cell. A tie is expected.

## Declared reference alternatives

All numbers here are authored error budgets, never instrument readings.
With known shared additive bias bounded by 20 mm and local errors bounded
by 1 mm per reading, a direct reading has 21 mm worst-case error.
Subtracting a simultaneous reference reading with the **same** bias
gives 2 mm. With an independent change of datum the two biases can add
and the bound becomes 42 mm. Two readings from a lost carrier both
disappear. A calibrated external fixture offering a direct 1 mm bound
is a strong alternative. A narrower [29,31] mm requirement tests whether
any reading is needed. The exposure budget allows 200 ms for registration
and measurement, 1,500 ms for withdrawal and 1,500 ms for approach.
A 400 ms replacement procedure misses the deadline regardless of accuracy.
No installation or sensing cost is measured on hardware.

I also isolate the two controller edits at 0.35 by executing the missing
factorial cells on both exposed conditions. Hold cone at 0.42 with a
70 mm lift, then hold lift at 60 mm with a 0.245 cone. The grid already
contains the other two. These four diagnostic runs cannot enter the
frozen campaign or establish a causal mechanism inside the solver.
