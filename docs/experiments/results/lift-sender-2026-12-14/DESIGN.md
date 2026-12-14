# Can a sender learned on one set of lifts earn the same decision on the next?

14 December 2026. I wrote this before enrolling either new panel. The
start point is [af073da7](https://github.com/manfromnowhere143/nisayon/tree/af073da726464853270365c5226e21aa4bf7521a).
I used all [previous resets](../lift-threshold-2026-12-14/ORDER.md)
as exposed development evidence. No further observation of them counts
as transfer.

## Question and primary test

Run the published rule directly at the start of each new trajectory.
The only selector input is an exact copy of the first coordinate of
the first normalized proposal. Call that value x. Choose threshold
0.023789018392562866 if `|x − 0.2065664827823639| < 12526887/268435456`,
otherwise zero. Use the exact binary value of the recorded center and
the exact rational radius. The boundaries go to zero. This choice
cannot consult a seed, label, later frame, deadline or simulator state.
Keep the chosen setting for the episode.

Use the original headless Lift policy, Panda, 20 Hz, controller,
seven-component inputs, reset, sender semantics and external cube
height predicate. The first update and the update following a hold are
mandatory. Otherwise send if the largest absolute component difference
from the previous transmitted vector is strictly greater than the
threshold. A hold still calls the recurrent policy and advances the
world. Do not perturb the actual command or simulate delay.

A lift completes on the first post-step height strictly above
`0.8 + 0.04` metres. Stop at 60 calls. A miss uses 60 calls. Require
completion on every assigned reset, no later and with no more sends
than always sending on that reset, and fewer sends across the panel.
Report completion, failures, gains, losses, delays and excess sends
separately. One failed obligation rejects a measured proposal.
Incomplete evidence cannot qualify it.

**Primary test.** Does the published rule meet all requirements
on panel A at the exact reading? Preserve this decision even if
the second panel or another rule looks better. Repeat on B. No
post hoc exclusions or adjustments.

## Two panels and a common menu

Take 32 assignments per panel, the size of the earlier transfer panel.
This is a finite engineering check, with no power or population claim.
For each panel A then B and index i from 0 through 31, use the first
four bytes of SHA-256 of ASCII `nisayon-lift-transfer-v1/P/i` as an
unsigned big-endian seed. Substitute the uppercase panel letter for P
and the unpadded decimal index for i. Check against committed consumed
conditions and shared reservations before acquiring. Retain every
assignment as spent, including interruptions. No replacement or retry
for the original assessment. Stop on invalid provenance.

A compares always sending, each of the five fixed thresholds below
and the published rule, in that order. Rotate the order left by the
reset index modulo the arm count. Run complete trajectories for all
arms, regardless of early outcomes. Each resets the simulator and
controller. Bind complete starts, records, costs, source and asset
identity. Check that every selector reproduces its corresponding
direct path, including its first proposal, actual send bits, issued
commands, heights and state stamps. Equality of the trajectories is
a test. Never splice a path or assume always sending equals zero.

| Menu index | Threshold |
| --- | ---: |
| 0 | 0.0 |
| 1 | 0.023789018392562866 |
| 2 | 0.03125 |
| 3 | 0.04645225405693054 |
| 4 | 2.0 |

After A, fit exactly the two rules below from A alone. Bind A's
archive digest and both full rules before **any** B execution. B
repeats A's seven arms and appends nearest then robust, with the same
order rotation. Run B even if A rejected every proposal. A failure on
A remains a failure. These are controlled simulation experiments.

**Second test.** Does the frozen robust rule meet all requirements
on B, both at the actual reading and under the hypothetical error
bound below? Compare nearest and every fixed setting on identical
conditions. Never train on B for this test. Report both panels
separately. No claims of statistical independence, blinding or
external evaluation.

## Rules fixed before enrollment

Set the design error to half the earlier impossibility radius,
`12526887/536870912`. This is a stress condition imposed on a copy,
not a measured tolerance. For each reset let the selector see any
real number in the closed interval about its actual x. Errors can
vary independently in the worst-case sense. Compare the entire
interval using the fixed-setting trajectories, including exact
ties. A single selector is a deterministic function of that copy.
The menu has no further effect on control or time.

For a single reset and choice let loss be the number of sends if
the per-reset requirements hold. Otherwise use one plus the sum
of all baseline sends, plus that reset's baseline sends. This
orders policies by the fewest resets with any violation, then the
largest guaranteed saving on conforming resets. Credit zero saving
on a violated reset. Only zero violations and strictly positive
savings qualify. Report diagnostic values even if no policy qualifies.

* Nearest minimizes that loss at each distinct observed coordinate,
  summed across exact ties. Select the nearest such coordinate for
  a reading, switching to the right at each midpoint. Break action
  ties by smaller menu index.
* Robust minimizes the sum of each reset's worst loss over possible
  readings. Only maximal sets of mutually compatible resets need
  decisions. Sort these sets from left to right. Break optimum ties
  by the lexicographically first sequence of menu indices. Switch
  halfway between the rightmost coordinate unique to the left set
  of an adjacent pair and the leftmost unique to the right, taking
  the right choice at equality. Extend the two extremes constantly.
  Neither rule can abstain.

For diagnosis on each complete table, also determine the best
attainable result versus error across the entire menu. Changes can
occur only when two uncertainty intervals first touch. Compare exact
integer optimization against an ordinary mixed integer formulation
using the same observations. Preserve disagreements. These optima
describe exposed tables and never substitute for the forward test.
Distinguish the loss of a particular rule from a missing menu action
or conflicting observations. Do not transfer an impossibility result
to other senders, sensors or resets.

## Scope and cost

The enrollment, development and frozen test remain local to this
workspace. Record every native attempt, including the repeated work
to test selectors against direct settings. Separate setup, native
execution, fitting, comparison, export and review. A controller policy
call, a sent vector and wall time measure different things. Network
traffic, physical behavior, owner value and human effort are unknown.
No deployment judgment follows.
