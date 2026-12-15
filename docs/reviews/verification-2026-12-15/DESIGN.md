# Fixed-weight verification study · development freeze

15 December 2026. Source `2e5dea2d4f4322b26961f3882e2b6d99b58db068`.
The [existing obligation](../../evaluation/CONFIRMATION_OBLIGATION.md)
and all old decisions remain in force. This is a separate simulation study.
The first eight development resets measure disagreement before setting the
final cap. The other 120 are an exposed finite reference. No reserve access
is allowed in this phase. The implementation and local registration of the
candidate must precede any reserved run. Keep simulated evidence separate
from the unresolved [owner comparison](../../OWNER_COMPARISON.md).

A separate lane generated the materials. Shared storage cannot establish
independent custody. Only the development list is distributed here.

| Object | Count | SHA-256 |
|---|---:|---|
| [Development](dev-seeds.json) | 128 | `792bc5ea9aa22370cad90d1e7374f26d4377ab5f5d0578b699e725984d1d0830` |
| Private reset vault | 8192 | `5ad85e0aac58c00924945131553e2372a2baea2df28cda1b7dfdcfcdc3c7ff50` |
| Private challenge | 75 | `cfcfd0271fc3bca578f681de892ddff43093709530db4cc0d5e976dc1cfae4f5` |

## What counts as a trial

Use a new headless robosuite 1.4.1 environment and controller per run,
MuJoCo 3.2.7 and the byte-pinned BC-RNN on CPU. Reset all random generators
and recurrent state. Pair runs by initial state and seed. Recompute every
step for 80 actions, including after a successful lift. An 80-step exposure
is a new study endpoint. Count one reset block, never individual frames,
as a sampling unit. Keep every assignment. A missing trial or unequal
paired initial state invalidates that comparison. Do not fill missing data.

Target is cube centre z strictly above 0.84 m on step 80. Three retained
capabilities are attainment above 0.84 m by step 50, above 0.86 m by step
80 and above 0.84 m throughout steps 76–80. Read simulator state directly.
The observation is conditional simulation, with no physical calibration claim.

Public development factors use one common old control. Perturb the observed
cube x position and corresponding relative component by 2/10/40 mm,
delay observations by 1/3/7 actions, invert 1/2/3 relative axes, multiply
the normalized translation command by 0.95/0.70/0.30, or restart recurrence
every 48/16/1 actions. Use the same physical execution for a scoring-only
change to a stricter final threshold of 0.842/0.85/0.88 m. Independently
rerun a metadata-only change as a null. Compare both directions for the
five action-affecting changes. These are doses. Actual direction and magnitude
come from the exhaustive finite panel. Never classify a designed fault as
measured harm. Only a measured loss of at least 0.05 on any endpoint counts
as medium or larger. Keep the reference overlap explicit.

## Separate decisions

The finite benchmark applies exact counts for success ≥ 0.90 and each
paired difference ≥ −0.05 on the declared frame. Include deterministic
curtailment. A statistical claim concerns future exchangeable reset blocks
under a declared conditional mean model. It cannot guarantee agreement with
a particular finite panel. Use one-sided 0.05 intersection-union for global
acceptance, a separate 0.05 family bound for rejection, otherwise unresolved.
Test 0.10 loss separately. Compare the 32-clean binary arithmetic only. It
cannot replace fresh confirmation. The group budgets are per change.
No licensing decision is made by ranking, by a failed shift test, by the
quietness of a monitor or by the number of fresh conditions alone.

Compare full, dependency, sequential, current SDK, guarded reuse and a
probe-only selector on identical development information. Report proxy
arms as such. Require G1 through G5 as supplied, including the complete
cost test, honest missing costs and a separate untouched incident. Require
at least 100,000 independent paths per null and report an upper binomial
limit. Before reserve, require qualifying alternatives, valid measurement,
a prospectively defined population and a usable cost ledger. Keep failures.
No reserved run is necessary to record an adverse development result.
