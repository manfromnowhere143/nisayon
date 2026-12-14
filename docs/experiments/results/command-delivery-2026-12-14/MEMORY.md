# What did the unissued command change?

After [the pending-input test](PENDING.md) I compared the two arms in
which the next scheduled command never reached the plant. At tick 175
the original job occupied 39.344333 ms. One policy skipped tick 176.
The other computed that job, finished one nanosecond beyond the imposed
edge and discarded its command. Both used bounded continuation twice.
The first later torque difference appeared at tick 177, followed by a
different integration state at tick 178. One trial fell. One finished.

This is an exposed follow-up, chosen because of that divergence. The
[handover evidence](handover.nisayon.zip) is pinned at
`20a415bee668dda3aa5ce629228ecb16a9eb4a058107de7c1f41fa501f840715`.
The [newer adaptive-overrun abstract](https://arxiv.org/abs/2610.18361)
describes optimizing miss handling on linear examples. I have not run
that implementation. My question concerns the internal update in a
specific nonlinear simulation, including a solver's previous primal point.
A different command after identical applied actions is compatible with
several causes. It does not identify any individual estimator or solver.

## Matched state intervention

Run all four one-period overruns from the measured panel that leave
a subsequent command opportunity. These begin at ticks 72, 200, 175
and 378. The longer misses already expire under both withheld-output
conditions. Do not select the 175 case alone.

Keep the exact one-nanosecond-late schedule on all four arms. Start two
independent instances of the same policy from reset. Give them the same
sensor packets and require identical commands and controller inputs
before the withheld update. At that update run the first worker. Let
the second retain its prior working state and advance its supervisor
alone. Both must produce the identical fallback and refusal count.
Retain the common delivery clock and the single continuous physical
simulation. No mid-trajectory snapshot is assumed complete.

Cross two choices in a two-by-two design. Carry the worker state from
before or after processing the discarded job. Separately initialize
the next solve from its earlier or updated primal point. Other internal
state includes estimator, phase, solver assembly, caches and contact
memory. Do not attribute this whole block to one component. The crossed
states are diagnostics. There is no claim that hand-composed states
are appropriate for a deployed controller.

Require the earlier/earlier arm to reproduce the skip trajectory and
the updated/updated arm to reproduce the computed-and-discarded one.
These are falsification controls even though the next job in the matched
schedule inherits one nanosecond of waiting time. Recompute all later
physics. Require equality of every input, applied command and sampled
state until the next command can affect the plant. Check both mixed arms
against the two endpoints. If either control fails, withhold attribution.
If neither factor alone determines the result, report that interaction.
Use the original task and service predicates, including failures and
unresolved ends. Include shadow computation in host costs. This study
uses imposed service demands. It does not propose a second worker on
the robot, release authority for expired outputs or a new timing claim.
