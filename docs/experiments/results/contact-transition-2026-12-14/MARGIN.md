# Two failures at different boundaries

I froze this follow-up after the [transfer panel](TRANSFER.md) and the
[guard diagnostic](GUARD.md). Both main campaigns remain closed.

## A dispatch can lose support while the available actions improve

The software design's radius rose from 4,085.5 to 4,122.5 µm, yet even
its frozen 1 mm dispatch failed the new envelope. For a reading of
27,688 µm it chose 18 mm. A possible target was 28,688 µm and the new
upper limit was 28,679 µm. The policy used every last micrometre of a
development interval. Buying a better reference does not change the
fact that this particular construction spends the entire margin.

Keep the fixture and paired-reading error budgets. Before seeing any
additional data, **shrink each original service interval equally on both
sides**, discarding empty intervals. Find the greatest shrinkage in
half-micrometre units still allowing one command per possible reading.
Use that policy and also test the original unshrunk policy. Check
interval coverage independently. Under the model, inward boundary
movement of at most that amount preserves this dispatch. It says nothing
about the probability of such movement, early termination or loss of a
command. This is a conventional worst-case margin calculation. A competent
conventional implementation can use the same information.

I will execute all five commands for both unchanged study designs on a
third panel (seed 62113 with 195 g and seed 62137 with 205 g). The 20
trajectories are shared across both dispatch rules. Both rules are derived
from the **first** panel. The second was used to select this question.
Report unserved or incomplete actions separately. A tie, a regression or
another loss of support closes the test. No fourth panel will be selected.

## One last solve on the identical problem

In the diagnostic run the guard ended the joint trial on seed 51083.
The last three status strings were all `solved`. Normalized constraint
violations exceeded one. The original-material software alternative
stopped on the other reset, seed 51071. The [OSQP method](https://osqp.org/docs/solver/index.html)
uses absolute and relative stopping tolerances. A solved status does
not certify every separately scaled row. The [earlier solver
comparison](../../../../experiments/ricci_numerics04/RESULTS.md) retained
the timing and accuracy costs of stronger convergence. Global solver
replacement regressed on the task.

Test a bounded intervention. At most once per trial, at the third
consecutive refusal, if a solved or solved-inaccurate result misses
the original row gate, solve again with the same problem and warm
start, using the [previous strict OSQP settings](../../../../experiments/ricci_numerics04/solvers.py).
Keep the original actuator, row, dynamics and supervisor gates. Capture
the problem identity on both calls, the original and revised residual
and the time. If a command changes, execute the rest of the trajectory.
The 20 ms delivery model stays in force. Report host overruns separately.

Compare both designs on both exposed terminal conditions and both third
panel conditions, eight executions. Use the corresponding original runs
as controls, including every nontriggering case. Require exact state and
action equality on unchanged runs and an identical prefix through the
last old applied torque on a retry. The new path must recover an actual
task and continuation to count. Report any new failure. These are
numerical diagnostics, outside the accepted engine contract. I will
not replace a qualification result or ship a controller based on them.
