# Can two complete traces start from incompatible states?

N117, 15 December 2026. Start at public source
`7eb730985aca00cb0b12d74ffedc4c8b38d7735e`. No new authorized matched
placement has been identified. Stop the physical intake at the missing
[post-compensation record](../decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner).
The owner decision stays open. Keep the reserve closed.

## Software scope fixed before running the controls

The [intake](../../../src/nisayon/evaluation/_inventory_coverage.py) checks
field presence and assignment membership. Does it also enforce the recorded
state equalities already required by [the native adapter](../../../src/nisayon/evaluation/first_case.py)
and [confirmation](../../../src/nisayon/evaluation/confirmation.py)?
A mismatch permits a change in the initial condition to masquerade as
a change in behavior. This is a structural screen. Preserve the full
evaluator, the old evidence and the original 32-pair requirement.

Use only copies of the exposed [Lift v3 simulation](../../experiments/results/lift-v3/summary.json).
Retain the original and an equivalent reordered document with explicit
pair IDs as positive controls. Keep the measured failures. Check both
reproduction and last fresh pair by replacing one side's reset and step
zero together with another valid digest. Separately change just the
initial digest, just the first state, one interior input and the last
input. Remove one input and supply a malformed one. Repeat one pair
fault with explicit assignments in reverse order. Preserve an incomplete
finding and a later contradiction together. Missing or malformed digests
leave coverage incomplete. Two valid conflicting digests invalidate it.
A pre-change inventory without evidence of these checks needs a new scan.

Compare the installed reader before and after with a direct check of
the equalities on the same decoded documents. Also run the full evaluator
against the original simulation store. Include a separate negative
control for the scope of internal consistency. Change both ends of one
internal link together. Only an independent copy of the trace can
settle whether it was actually recorded. Keep this control outside the
count of decidable disagreements.

Retain the first failing input, all answers, costs and limits. Require
both intact examples eligible and no damaged example eligible in the
decidable panel. Preserve the UR5 disposition and the earlier [coverage
controls](../coverage-2026-12-15/README.md). The equality check says
nothing about statistical independence across resets, unobserved
physical motion, controller effort, economics or deployment.
