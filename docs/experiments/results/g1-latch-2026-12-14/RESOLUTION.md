# Could the result depend on a 2 ms integration step?

14 December 2026 · Second follow-up, specified after the installed challenge

The two falls recurred at 333. Neither recurred one command earlier or
later. I now want to know whether changing the integration inside that
one interval also changes the decision.

Use the same 220 g reset and imposed service. Keep the entire prefix and
the hold at 333 fixed. In that interval only, divide each 2 ms step into
two equal integrations, then in a separate run into four. Preserve the
2 ms sensor sampling, 20 ms control, disabled intervals in physical time,
contact parameters and evaluator. Record time and the generalized
actuator contribution on **each** smaller step. Restore the original
numerical step before the next sensor capture. Continue from the state
actually reached. Changing the integration step can affect contact
resolution, including [solver regularization](https://mujoco.readthedocs.io/en/3.3.2/modeling.html#solver-parameters).

At each resolution, run the intact control followed by the four masks
from retry 15 through 18 in order. Compare each pair within a resolution.
Report any changes to the intact task, the two opposing decisions,
the first violated obligation and the fall sample. If a control fails,
it no longer supplies a supported reference at that resolution. If a split
disappears, restrict the claim accordingly. Preserve all ten attempts.

This is a local numerical sensitivity check. It cannot establish
whole-trajectory convergence, physical accuracy or a rate of failure.
