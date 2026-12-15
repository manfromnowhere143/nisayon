# What does a discarded result leave in the worker?

15 December 2026 · Exploratory diagnosis after seeing A41 in the
[primary panel](PLAN.md). Freeze before crossing the internal updates.

In trials 28 and 29 the informed scheduler omitted jobs at 226 and
229. In 32 and 33 the pending scheduler started both. The receiver
rejected both late results. All four runs used the local continuation
at 226, 227, 229 and 230. The first two finished. The other two reached
three timely controller vetoes at 327–329. The first physical difference
appeared after the timely decision at 228.

Use only the exposed common sensor draw. Fix those four fallbacks and
no other timing losses. At 226 and 229 separately retain either no
worker update, only the OSQP primal warm start, everything except the
warm start, or the complete update. This makes sixteen full G1 histories
from reset, including both single-call contrasts. Keep both 227 and
230 absent. Regenerate downstream observations. No re-use of future
measurements. Retain controller refusals and post-setdown outcomes.

The [controller](../ricci_brain01/ricci_brain/control.py) constructs
a new optimizer and supplies its previous solution vector. This is
one identifiable source of numerical memory. The other group includes
the estimator, hypothesis bank and remaining worker state. Do not
attribute an effect in that group to a single component.

To retain only the vector, start an extra worker from reset, drive
it with the same evolving observations, check its preceding replies,
execute the disputed update there and transfer only the resulting
vector to each remaining copy. Discard the extra copy. For the opposite
intervention restore only the previous vector. This offline operation
has no claim on live scheduling cost.

Require the two extreme treatments to reproduce each corresponding
measured history, including effort and task, at both loads. Check
common inputs through each intervention and the delayed application.
Report interactions and any failures. This diagnosis cannot qualify
a rollback rule or repair a measured run.
