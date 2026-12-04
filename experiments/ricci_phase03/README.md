# Explicit phase semantics under native execution

**4 December continuation.** The [numerical follow-up](../ricci_numerics04/README.md)
qualifies PIQP on the captured QPs, then rejects both full controller substitutions
after native regressions. The historical results below retain their original scope.

The original Ricci recovery study exposed a floating-point phase boundary and
rejected approximate QP solutions with independently feasible witnesses. This
experiment isolates a declared sampled-clock intervention while retaining the
original controller, measurements, numerical tolerances and task rule.

The frozen comparison executes 34 original and 34 candidate episodes from reset.
All original trajectories reproduce RB-02 exactly. Candidate completion rises
from 14/34 to 19/34, but three previously successful cases regress. **The candidate
is rejected for promotion.** These are exposed development conditions.

Read the [prospective contract](CONTRACT.md), [results and costs](RESULTS.md),
[source materializer](materialize.py), [bounded executor](run_frozen.py) and
[separate trace audit](audit.py). The [compact evidence record](../../work/research/edpi-predictive-2026-12-03/retention.json)
binds protocols, manifests, command receipts and separately retained raw stores.
The source alone does not contain the approximately 3.51 GB native stores.

This is a research harness. It establishes sampled-clock behavior in the retained
simulations, not a deployable controller or a physical safety guarantee. Resolve
the lost and censored cases under the original numerical obligations before
introducing predictive control or running fresh confirmation.
