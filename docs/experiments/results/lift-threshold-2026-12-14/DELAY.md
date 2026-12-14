# What delay is unavoidable on the exposed panel?

The [zero-delay result](EXCLUSION.md) stands. I have seen all the
transfer and exclusion observations, including the failure of the
chosen setting. If I set aside the one-call delays in the retained
violations, the existing proof leaves just one interval open, from
0.023789018392562866 through 0.025582909584045407. That observation
motivated this diagnostic. A gap is not a working setting.

Keep the same 32 resets, sender, simulator, policy, task, timing, cost
definition and 60-call deadline. Require completion everywhere, no
increase in sends on any reset, and fewer sends in total. For each
fixed threshold satisfying these constraints, define its loss as the
largest positive excess in completion calls over always-send on any
reset, or zero if there is no delay. What is the smallest possible
loss over all binary64 settings in [0, 2]? Infinite means no setting
satisfies the constraints. This computes a cost of the restriction.
It cannot change the original zero-delay verdict, admit a setting,
or supply new confirmation.

## Test fixed before collecting additional paths

Use the original [transfer records](transfer.nisayon.zip) and
[exclusion evidence](exclusion.nisayon.zip), the latter with SHA-256
`b33f88d9ec8ddb7bab9ec88c55b799dd2f677a271ad758e37ddd026fd939b852`. Count acquisition of those paths once.
For integer loss budgets starting at zero, remove every interval
refuted by an actual reset. In increasing threshold order challenge
the least remaining value. Check the eight resets in the previous
order first and then the rest in increasing order. Skip covered paths
on that reset. Acquire the first missing path from reset and repeat.
If all settings are excluded, advance the budget, retaining all paths.
Stop when a setting has support for every reset, when all budgets
through 60 are excluded, or after 160 additional discovery runs.
Report an open bound if the cap interrupts the proof.

No special search over total savings is necessary here. Always-send
failed on 220026. Completion there forces at least one hold under the
deterministic premises, so no-increase on all resets implies a strict
aggregate reduction. Verify this on the actual upper-bound witness.

Recheck every new region at its highest included setting in a different
process with the direct sender. For a finite bound, run that specific
witness directly across all 32 resets in another process and check all
trajectories. Stop on inconsistency. Require a covering lower bound at
one call below the claimed minimum, or the domain lower bound for zero.
Check interval endpoints, labels and coverage with ordinary script
arithmetic as well. Report costs and unresolved cases. This concerns
discrete simulator completion times only. It does not measure command
latency or a physical delay.
