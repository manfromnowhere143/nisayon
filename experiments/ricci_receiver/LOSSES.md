# Which late replies preceded the numerical stop?

Exploratory follow-up chosen after inspecting the measured and
[controlled](CALENDAR.md) results. Leave the measurement decision fixed.

Trial 9 stopped with a usable candidate at every deadline. It had a
deliberately late reply at job 31, two further late replies at 241 and
242, and timely numerical vetoes at 345, 354, 355 and 356. Every job
started. The solver reported solved on the last three calls. The
normalized residuals exceeded the original limit. An available backup
cannot change the controller's three-refusal rule.

Use the [N126 controlled runner](../ricci_service/screen.py) on block
7, OSQP A, friction 0.60 and the original observer. At the original
2 ms step and the existing 1 ms sensitivity setting, cross all eight
subsets of these three losses. Selected losses complete the update
and miss validation. Other computed results arrive by the edge.
Keep all other decisions, tolerances, task predicates, stopping rules
and sensor draws at their original cadence. Restart the simulation
for every assignment. This schedule makes no claim about realizable
worker availability or elapsed solve cost.

Require the original controls to match N126 at each step and the
three-loss 2 ms history to reproduce trial 9 exactly. Check every
one-loss contrast for a shared history before the changed opportunity.
Report missing exposures, interrupted runs, first changes and complete
outcomes. A result dependent on integration step stays unresolved.
Do not infer a general timing threshold, a physical defect or the
benefit of a different controller. No new acquisition or policy search.
