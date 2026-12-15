# Which part of the controller changes?

A failed numerical check happens after Ricci has processed an observation,
estimated contact, advanced task time and assembled a quadratic program.
Calling the policy again would process the same sample twice. The
[adapter](bridge.py) instead gives a second numerical method access to
the existing problem before the supervisor receives a proposal.

## Preserve the question the solver answers

For decision vector x the objective is ½ xᵀPx + qᵀx. The 59 entries
of x represent 35 generalized accelerations and eight three-axis forces.
Lower and upper bounds apply to the same matrix Ax throughout.
The [contact implementation](../../examples/qualification/contact_transition/native.py)
loads a service variant with an adjustable cone. The study uses 0.42
on every job and changes sole friction only in the simulated plant.

Earlier records bind the controller source. To keep those records
replayable, the adapter compiles a local copy of the recognized method.
It checks the active code object, keeps construction through the original
matrix assembly, and puts the existing return and qualification statements
in a function that can check either proposal. The assignment to the
next primal vector occurs once, after choosing the numerical outcome.
This arrangement depends on the pinned Python source and code layout.
A change in that layout requires renewed verification.

The first solve in A, B, C and the development control X uses OSQP
with the existing primal initialization. The second solve uses the
already constructed data. B uses the same OSQP workspace. C and X
use the [existing dense PIQP bridge](../ricci_numerics04/numerical_solver.py),
which partitions the original rows into equalities and inequalities.
D uses that bridge on every service solve. It validates any inherited
primal argument and starts cold. The [controlled runs](evidence/controlled)
check the incoming primal, estimate and primary diagnostics at the first
changed proposal. All later observations and motion are recomputed.

## A candidate must survive the original checks

The [controller](../ricci_brain01/ricci_brain/control.py) requires a
finite vector, eligible status, each unscaled row within its tolerance,
a dynamics residual at most 0.001 and admissible joint torques.
The [supervisor](../ricci_brain01/ricci_brain/policy.py) checks the
command and input once. The [receiver](../ricci_state/trial.py) binds
the proposal to its job and marks validation under the selection lock.
The [reader](review.py) checks the sender and receiver timestamps, the
digest acknowledgement, the selected fallback, delayed application and
availability for the next dispatch. A lost start is distinct from a
late reply.

| Numerical event | Candidate for this job | State carried to the next job |
| --- | --- | --- |
| No QP or no qualified solve | Original fallback | Incoming primal |
| Qualified primary | Primary | Primary primal |
| Qualified retry through 18.75 ms | Retry | Retry primal |
| Retry qualifies after 18.75 ms | Original fallback | Retry primal |
| Receiver subsequently rejects a late reply | Receiver fallback | Most recent qualified primal |
| X computes an alternative | Original fallback | Incoming primal |

An input fault or pre-solver refusal cannot trigger recovery. Neither
the receiver nor a new disposition changes the state. The worker cannot
take a new job until the previous exchange ends.

## Why this comparison

The [legged-control solver review](https://arxiv.org/abs/2510.21773v3)
separates initialization from workspace reuse and compares attained
accuracy. We retain the setup and solve costs in both paths. The
[original Ricci comparison](../ricci_numerics04/RESULTS.md) already
screened eight numerical configurations. Its task regressions motivated
the comparison between intervention on selected jobs and replacement
throughout. We did not repeat the broad screen.

[ElastiQP](https://arxiv.org/abs/2609.19080v1) addresses conflicting
constraints with an elastic formulation. The earlier Ricci cases have
[feasible numerical witnesses](../ricci_deadline/FOLLOWUP.md). Adding
slack would change the experiment. [FAME-QP](https://arxiv.org/abs/2611.13766v1)
targets GPU execution for dense linear MPC. This comparison allows one
existing Mac CPU worker with a 20 ms receiver deadline. GPU execution
and speculative parallel solves would require a different resource
comparison.

See the [OSQP stopping tests](https://osqp.org/docs/solver/index.html),
[Python wrapper](https://github.com/osqp/osqp-python/blob/v1.0.4/src/osqp/interface.py),
[PIQP settings](https://github.com/PREDICT-EPFL/piqp/blob/v0.8.1/include/piqp/settings.hpp)
and [solver loop](https://github.com/PREDICT-EPFL/piqp/blob/v0.8.1/include/piqp/solver.hpp).
The actual [interruption probes](screen.py) and [six retained comparisons](evidence/screen.json)
apply to the locked installations. We make no worst-case execution
time or physical actuation claim.
