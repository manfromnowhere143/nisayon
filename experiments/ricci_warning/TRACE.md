# N125 · What followed the missed reply?

Development only, 15 December 2026. Recreate A, B, C and D from the
[frozen N124 enrollment](../ricci_recovery/PLAN.md) in blocks 2, 5 and
7. Compare on-time delivery with just one validation at 22 ms, at 325
in block 2 and 31 in the other two. Every job starts in this experiment.
Keep the original 20 ms selection rule, guard, task, delay and evaluator.
No archive load. Check the first two pairs against [both branches](../ricci_recovery/evidence/falls.json)
and the delayed block 7 against its [controlled run](../ricci_recovery/evidence/sensitivity.json).
Block 7's live observation ends unresolved. Do not infer the result of
removing the delay until the new branch is evaluated.

Check the history through the instant of changed issue. Keep the actual
applied input and drive hash, arm-local proposal and receiver decision
separate. Inspect sensor innovations and the policy's own actions along
with the support predictions. Treat force disagreement and estimator
error as possible explanations. Choose no trigger from a fall label.

## Clock and units

At job j, the controller predicts the state at j + 1. A selected torque
is latched at j + 1. The next delivered observation after that interval
arrives at j + 2, sampled 16 ms into the application interval. Compare
a point-force proposal only when that same torque was selected and
applied without change. Report components in the respective moving
ankle-link axes, about that link's origin, force in N and moment in N m.
This is an end-of-interval tracking discrepancy against an instantaneous
target. It includes dynamics, model and pose error. The simulator's
actuator efforts and physical trace stay outside the controller.

## Resource check

The host showed 391 MiB available on entry and 444 MiB at design.
Use the installed pinned environment. At 24 × 800 rows and an allowance
of 4 KiB compressed per row, allow 75 MiB for traces. Reserve 25 MiB
for indexes, logs and later comparisons, two further trace copies for
Git and integration, and 64 MiB for transient writes. Check free bytes
before launch and between blocks. Do not remove records. Record actual
bytes, wall and process CPU. The calendar here is controlled. Time paid
by instrumentation in replay cannot qualify live performance.
