# What would it take to finish after the missed commands?

15 December 2026 · Exploratory follow-up before enumerating any schedules

Restoring just validation 227 extended the 228-release prefix to 231
releases. The original task remained unresolved. Test whether making a
few validations timely could recover useful work. No solver, task
threshold, nominal controller or contact edit is permitted.

Use the same candidate reset and the same simulated outage at 225–230
inclusive. Each of those six calls has a modeled validation duration
of 30 ms. A restored slot takes 20 ms. The original controller checks
admission every release. This intervention isolates its timing rule.
A 30 ms service would affect later releases on a single nonpreemptive
worker. The comparison makes no claim about such a scheduler.

Count the restored slots. Three successive late calls always stop the
run, even if the solver would return an acceptable torque. With at most
one timely slot, six calls include a run of three late calls. Two is
a lower bound for avoiding exhaustion. Passing that screen alone
does not imply useful recovery.

Run every assignment of size zero, one and two in closed loop, even
those the bound rules out. Include the first two, last two and evenly
spaced pairs. Also run all six restored, which must reproduce the
nominal motion. If no pair finishes, increase the budget one slot at
a time. Complete each level through the first with any success. Keep
all outcomes and leave untested supersets unknown. Check the bound
and every unmodified prefix. Repeat the first successful set in
lexicographic order and the first failing set at the same cost, if
one exists, from fresh reset. Compare whole histories. These repeats
check execution fidelity, not independent confirmation. Charge search,
prefix setup, verification and repeated executions separately.

A completion here is the original simulated setdown with every original
constraint. A terminated prefix is censored. Never count a longer prefix
as task success. This is a finite counterfactual result for one exposed
world, with no authority to schedule hardware or claim an improved policy.
