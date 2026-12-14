# What can the first command tell the sender?

Suppose two possible resets can produce the same reading. A sender
must take the same decision at that reading, even if each reset has
several good options. The complication for cost is that one reset
may be compatible with many readings. Charging for each would count
the same lift repeatedly.

The [design](DESIGN.md) fixes the decision and the measurements.
The [solver](../../../../src/nisayon/engine/reading_policy.py) takes
a complete table. Each row has an exact scalar, the baseline cost,
the cost of every action and a Boolean for each action recording
whether it met every obligation on that row. A false entry means an
observed violation. A missing observation cannot be encoded as one.

## A finite optimum with real-valued readings

Write the interval of readings for row i as Iᵢ = [xᵢ − e, xᵢ + e].
The unknown error affects only the copy used for this decision.
Changing the copy can select another complete trajectory. It cannot
affect that trajectory in any other way. No probability model is used.

Let B be the total baseline cost. On row i assign each admissible
action its observed cost. Assign each violating action B + 1 plus
the baseline cost on this row. Since every admissible cost lies
between zero and the row baseline, minimizing total loss first
minimizes the number of rows with any violation, then maximizes
the savings guaranteed on the remaining rows. A compromised row
earns no saving. Qualification still requires zero such rows and
strictly positive savings.

For any rule take the maximum loss over Iᵢ separately for each i,
then add those maxima. This objective allows the worst readings
to arise together. If the errors shared a bias or obeyed a joint
constraint, that assumption would need to change.

### Reduction to maximal blocks

Sort rows by x. For each reading, the compatible rows form a
consecutive block. A block can share a reading exactly when its
width is at most 2e. Necessity follows from the triangle inequality.
For sufficiency take the midpoint of its smallest and largest x.

Keep the distinct inclusion-maximal blocks, ordered from left to
right. Their left and right indices both increase. For each, sample
one action from any proposed rule at a reading realizing that block.
These actions give a lower bound on the rule's worst losses because
only some readings were considered.

This bound is attainable. Between adjacent maximal blocks, let u
be the largest coordinate belonging only to the left of this pair,
and v the smallest belonging only to the right. Then v − u > 2e.
Otherwise the intervening rows, including u and v, could share a
reading. A maximal block containing both would lie between this
adjacent pair. That is impossible. This argument includes intervals
that just touch.

Switch at (u + v)/2, assigning equality to the right. Every row
unique to the left ends strictly before that cut. Every row unique
to the right starts strictly after. Each row belongs to successive
blocks, so the constructed rule uses exactly the relevant actions
on its interval. Equal coordinates stay together. Thus a sequence
of actions on the maximal blocks suffices even when optimizing over
arbitrary deterministic functions on real readings. At zero radius
the construction gives nearest-coordinate selection. This extension
outside the measured intervals is a design choice with no guarantee
on a new reset.

### Charging each reset once

Process blocks in order. After assigning an action, update the largest
loss so far for each live row. When a row leaves the sequence of
blocks, add its loss once and forget it. Two prefixes with identical
live losses have the same continuation costs. Keep the cheaper prefix,
then the first in lexicographic order on ties. At the end no row is
live. Reconstruct the piecewise rule and check its loss directly
over the closed reading intervals, including switch equalities.

The state count can grow rapidly with the menu and overlap. This
implementation targets small complete tables. It assumes the row's
consequences depend only on the selected action. It does not solve
a process that makes a new decision at each observation.

### Finding every change of the optimum

The maximal blocks can change only at half the distance between two
observed coordinates. At equality the new overlap already counts.
Widening intervals cannot improve the best loss, since each fixed
rule faces at least as many possibilities. Equal optimal scores at
two radii therefore certify the entire range between them. The
reader recursively subdivides only the ranges with different scores.
The final value continues after the largest pairwise half-distance.

### Independent arithmetic

The [conventional comparison](../../../../examples/qualification/lift_threshold/panel_milp.py)
uses the same pinned records and a separate sender calculation.
It enumerates all sets of compatible rows at interval endpoints
and between neighboring endpoints. For each distinct set S, choose
one binary variable per action with their sum equal to one. Bound
each row's loss variable below by the cost of every choice relevant
to that row. Minimize the sum of those loss variables. An action
for each distinct set suffices because choosing from the readings
that realize that same set can only reduce the row maxima.

The script challenges both ends of every reported plateau among
the critical radii. It asks [HiGHS through SciPy](https://docs.scipy.org/doc/scipy-1.13.0/reference/generated/scipy.optimize.milp.html)
for a zero relative gap, checks the assignments, recomputes their
loss with integers and compares the solver's reported bound.
Floating-point solver agreement is a cross-check. The exact argument
comes from the finite recurrence and the independent small-case
[enumeration](../../../../tests/engine/test_reading_policy.py).

## Relation to earlier methods

* [Metelli and colleagues](https://proceedings.mlr.press/v119/metelli20a/metelli20a.pdf) study action persistence
  in batch reinforcement learning. Here the recurrent policy still
  runs at every step, including each repeated command.
* [Zhang and colleagues](https://papers.neurips.cc/paper/2020/file/f0eb6568ea114ba6e293f903c34d7488-Paper.pdf)
  analyze policies under perturbed state observations. The copy here
  affects one decision only, which makes a table of complete executions
  sufficient under the stated assumptions.
* [Dai and colleagues, section 2.3](https://proceedings.neurips.cc/paper_files/paper/2023/file/9b867f0e56c4c085ef1cfdad691db5f6-Paper-Conference.pdf#page=3)
  also use intersections of perturbation neighborhoods, in multiclass
  classification. A lift may have multiple qualifying actions with
  different costs.
* [Dechter's treatment of variable elimination](https://ics.uci.edu/~dechter/publications/r48b.pdf)
  provides the broader dynamic programming context. In this ordered
  problem a row's live maximum retains what future choices need.

These sources establish relevant methods. The empirical question is
whether a rule built on one set of lifts preserves those obligations
on another. An optimum on a fixed table alone cannot answer it.
