# Does a missed command also lose the touchdown reference?

The [filter-only test](OBSERVATION.md) correctly predicted three of four
trajectories. On the 205 g interruption at tick 378 it failed. Both
simulations completed. At job 380 the packet, task clock and solve
status agreed. The largest torque difference was 0.0076622 N·m. The
integrated states first differed at tick 381. I retain the failed
prediction in the [observation archive](observation.nisayon.zip),
`ea2c8609c3a5b149476bec708b0763a6183e29e2ca9db3b0d62ffecdb4f634f4`.

The [phase comparison](../../../../experiments/ricci_phase03/README.md)
already showed how changing time semantics can lose G1 tasks. I leave
the original floating-point clock intact. The [policy](../../../../experiments/ricci_brain01/ricci_brain/policy.py)
waits for three indications of left support. Its [controller](../../../../experiments/ricci_brain01/ricci_brain/control.py)
takes a spatial reference from the estimate at confirmation. Equal
subsequent clock values need not imply equal spatial references. This
mechanism is a hypothesis. The observation and actuation distinction
and literature in the preceding study still apply.

## Prospective control

Use all four exposed histories with a partial interval left. Run two
arms from reset. Process the latched sample through the original policy
up to the call to solve, without running that solve or changing the
actuator history. Retain these updates in one arm. In the other restore
only the landing count, confirmation, phase delay and left anchor to
their pre-update values. Alternate order by case. Keep the estimator,
packet counter and belief update in both. The current task time is
recomputed from the delay at the next valid observation.

Require identical actions and observations until the next worker can
intervene. Check the actual support predicate, counter, confirmation,
time and anchor transitions on the missed sample and the next release.
At 378 I predict confirmation at 379 versus 380 and distinct spatial
references. I predict the preserved arm will reproduce the updated
worker with the earlier solver point and the deferred arm will reproduce
the filter-only trajectory. Compare **all** signals used in the earlier
test. A single mismatch counts against the corresponding prediction.
A different anchor alone cannot establish the cause of an earlier fall.

Report measured pre-solve processing separately against the remaining
time. Include the local control transfer, omit external capture. Record
interventions that would overrun. Fixed-clock results still use the
original skip input sequence. No production authorization, new
confirmation, physical measurement or benefit over the pending-command
rule follows from this explanation.
