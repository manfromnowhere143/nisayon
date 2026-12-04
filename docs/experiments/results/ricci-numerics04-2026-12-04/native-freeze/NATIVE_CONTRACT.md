# Conditional native numerical intervention

This follow-up is permitted only after the complete recorded-problem audit shows
PIQP 0.8.1 passing the declared numerical screen and native success status on every
selected problem, in all three repetitions. Otherwise retain the offline result
and do not execute this follow-up. No alternative results from this native
comparison have been observed when this contract is written.

Run all 34 exposed phase-study assignments from reset under each frozen phase
implementation, replacing only the QP solver with the audited dense PIQP settings.
Use MuJoCo 3.3.2, NumPy 1.26.4, SciPy 1.13.1, the same model assets, sensor seeds,
physics configurations, scenario interventions and modeled command timing.
Keep the original QP objective, constraints, command-admission checks and task
evaluator. PIQP initializes cold. An added adapter and locked environment declare
this numerical intervention; no original producer or native record is overwritten.

This gives a two-by-two comparison: legacy/sample-based phase semantics crossed
with original OSQP/PIQP. The two original cells are the exact retained phase-study
runs whose input manifests and original computation were rechecked. The two new
cells recompute every observation and subsequent physical state from their own
actions. Solver substitution begins with initialization, before the first command.

The evaluator must verify all input assignments, producer identities and manifest
closures, recompute the existing task outcome from retained truth, audit the
sample-based phase contract and report completion, censoring, gained/lost cases,
command rejections and measured policy wall costs. Compare numerical effects
within each clock, and clock effects within each solver. Do not collapse these
into a pure phase-rounding or diagnostic-action effect.

Reject promotion if any previously completed case regresses or any nominal case
does not complete. Even a nonregressing development result only nominates a
candidate for fresh confirmation; it does not establish population transfer,
hardware feasibility, predictive-control readiness or independent owner value.
Every failure and censored prefix remains retained. Resource bounds are inherited
from the reviewed 34-case runner: at most 40 cases and 3 GiB per clock cell, with
an explicit free-space floor and execution timeout. No physical robot is operated.
