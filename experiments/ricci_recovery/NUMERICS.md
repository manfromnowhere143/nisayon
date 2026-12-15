# Which test did the solution pass?

N124 · Development choice before timed comparison · 15 December 2026

I reconstructed the [three interruptions](../ricci_deadline/FOLLOWUP.md)
from the active contact controller. The nine terminal jobs yielded
[six distinct problems](evidence/problems.json.gz). Each record includes
the quadratic and linear objective, the original rows, bounds and tolerances,
incoming primal vector, outgoing primal and dual vectors, settings and diagnostics.
The previous feasibility witnesses were never supplied to a solver.

[OSQP](https://arxiv.org/abs/1711.08013) measures the infinity norm
of the primal residual Ax − z against an absolute term plus a relative
term times the larger of the norms of Ax and z. Its dual check uses the
largest norm among Px, Aᵀy and q. The [installed settings](https://osqp.org/docs/interfaces/solver_settings.html)
use ten scaling iterations and unscaled termination, tested every 25
iterations. Absolute and relative tolerances both start at 0.00001.
The binding does not expose z. I bounded the unknown maximum between
‖Ax‖ and ‖Ax‖ + ‖Ax − z‖ in the infinity norm.

The nominal primal threshold was between 0.0032807 and 0.0032813.
All six primal residuals were below it. Each proposal exceeded the
right ankle row tolerance of 0.001. Five solves reported solved and
unsuccessful polishing. One reported solved inaccurate at iteration
2,000 with no polish. A returned point below both nominal bounds does
not reconstruct the internal termination history. The [approximate
test](https://osqp.org/docs/interfaces/status_values.html) permits a
factor of ten. The saved stationarity residuals and dual limits allow
an independent comparison.

## One conventional continuation

After a finite solved or solved-inaccurate candidate exceeds a row
tolerance, allow one continuation on the same OSQP workspace. Change
only the relative tolerance to 0.000001, cap the continuation at 300
iterations and pass the remaining time limit. Leave polishing enabled.
At this scale a tenfold reduction places the nominal global primal
threshold inside the tight row tolerance. Every returned vector still
faces the original checks.

In OSQP Python 1.0.4, updating settings alone left an earlier solved
status on a continuation with primal residual 0.03086. I retained
that diagnostic in the first archive. The [solver source](https://github.com/osqp/osqp/blob/v1.0.0/src/osqp_api.c)
checks for an unsolved status at the iteration cap. An update of problem
data resets the status. Refreshing the identical q after the settings
change returned maximum iterations reached in that case. This is the
single conventional candidate for live use. There was no parameter sweep.

The [second calculation](evidence/screen.json) used that refresh.
Three of six proposals passed the status and row criteria. All six
[PIQP](https://arxiv.org/abs/2304.00290v2) proposals passed those checks.
The [earlier solver study](../ricci_numerics04/RESULTS.md) showed why
these checks alone cannot justify replacing a controller.

## Worker and receiver

The experiment uses the [pinned native bridge](../ricci_numerics04/numerical_solver.py)
cold for each PIQP call. The common initial torque comes from the existing
fixture prescription. Every subsequent QP in D uses PIQP, including
ordinary jobs. A, B and C use the original OSQP for the first proposal.
The X development control computes C's alternative but keeps the original
fallback and primal. All arms share the digest receipt, pending dispatcher
and a single worker. Each job calls the policy once.

The second solve requires an available QP, valid fresh sensors and
the row rejection above. It can enter by age 16 ms and launch by
17.25 ms. The 20 ms budget includes 0.50 ms for qualification and
1.25 ms for the remaining policy, serialization, delivery and receiver.
Check the completed qualification by age 18.75 ms. These reserves
are experimental. Only the actual receiver decides timeliness.

The pinned OSQP binding returned a time-limit status in a 1 ns probe.
The [PIQP settings](https://github.com/PREDICT-EPFL/piqp/blob/v0.8.1/include/piqp/settings.hpp)
expose an iteration cap. A one-iteration probe reached that cap.
The Python bridge exposes no cancellation or wall-time limit. A started
call may overrun. Keep the worker occupied until its actual return
and receipt. Exclude an over-budget alternative from the current
command. A qualified vector remains the next warm start even when
the worker cutoff or receiver rejects delivery. An unsuccessful solve
leaves the incoming vector alone. X never commits its alternative.
No acknowledgement restores or clears a vector.

Development uses exposed N123 histories 10, 15 and 06. The first two
stopped and the third succeeded with fallback. Fixed delivery omits
host delay except the lost reply at 31 in case 15. All five arms then
run live on the exposed reset from 15, holding the reply until age
22 ms at 31. Archive work is absent throughout N124.
