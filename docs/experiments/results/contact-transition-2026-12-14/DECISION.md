# Can a changed sole and its controller still leave both hands available?

14 December 2026 · Decision after an exposed baseline pilot, before the grid.
I use the original [G1 task](../../../../experiments/ricci_brain01/protocol.json)
and keep its 13 s horizon. I then ask the same controller to withdraw both palms
and approach an inspection height. Dropping the load to free the hands fails.
Starting the estimator or simulator again between operations fails.

## Why another operation is needed

At [the source I started from](https://github.com/manfromnowhere143/nisayon/tree/588f1b57823f67e2b092e3b1ff1253bcd6668208),
passing `dict(mu_milli=600, cone_milli=420, lift_mm=60, park_mm=60)` to
`nisayon.engine.succession_review.policy` raises `ValueError`. That reader
binds a slider and its own signals. [Recovery](../../../../src/nisayon/engine/recovery.py)
can account for a missing execution. It cannot locate the hands. Brain 01's
supervisor permits short torque continuation and explicitly leaves safe stop
unestablished. Its old force inequality uses 0.42 on each tangential axis.

I keep those sources unchanged. One writer will reserve trials, enroll a
joint artifact against the actual head and record both commissioning evidence
and the admission decision. A separate reader will derive task, parking,
inspection and promotion from samples. The experiment supplies the only G1
producer. The simulator instantiates the prescribed configuration. Installation,
fixture provision and the inspection datum are declared premises. Even when a
stage fails I need to know which plant was last observed.

## Feasibility and entry requirements

My exposed seed 11, 150 g run on macOS arm64 completed the original
task at 11.72 simulated seconds in 7.60 wall seconds including 2.04 s startup.
Changing sole friction to 0.04 produced 0.04 in actual right-foot contacts
during a separate 0.2 s check. The candidate adapter reproduced **all 650**
post-step integration states exactly on the original case. Continuing to 16 s
took 7.02 s total. The palms were 59.0 and 58.3 mm above the original tray
plane at 14.5 s, then 32.7 and 31.7 mm at 16 s. I used this pilot to choose
the following development margins. They are design choices for simulation.
The pinned CPU path is runnable. I do not need the Lift fallback.

* Keep every original prerequisite and constraint through 13 s. Keep the
  constraints and released, supported, stationary tray through the extension.
  Record the 50 Hz evaluator signals, 2 ms physics, one-command delay,
  original transducers, registered reset pose, controller memory and applied
  sequence identity. Check the effective contact parameters. No mid-run reset.
* Task gain is at least **5 mm more sustained lift** than the admitted parent
  on every pair. Use the best minimum unsupported clearance over 20 consecutive
  samples, in metres, with the original 35 mm lift requirement throughout.
  This avoids a peak or a selected favorable pair. The other traits may vary
  within the absolute bounds. Use the same external rest plane throughout.
* Park both palm sites at least 50 mm above that plane throughout samples
  715–725. Return both to 30 ± 8 mm throughout 790–800. These are world
  site-height requirements, with no claim about collision-free hand volume,
  grasping or optical performance. Require an actual change of height.
  The station supplies 3,200 ms beyond 13 s including 200 ms modeled
  commissioning overhead, charged to every trial. A slower check can leave
  enough for parking alone. Check that distinction even if an offline
  simulation runs longer. Missing installation or reference stays unresolved.
* Search the complete exposed panel (seed 11 at 150 g and 23 at 250 g).
  Original friction 0.60, cone 0.42, lift and park commands 60 mm.
  Search friction 0.20, 0.35, 0.50, 0.60 and 0.80, cone slope 0.7 times
  each coefficient and 70 mm lift. Include the unchanged-plant option.
  Test all four crossed configurations per proposal. Buy a new trajectory
  whenever dynamics, command or reset changes. Old-controller failure on
  a changed plant is diagnostic. A censored candidate without a decisive
  violation remains unresolved. Never waive a violated obligation.
* Compare full fresh and identical-input reuse scripts and the engine on
  the same fixed panel. Only a completed **development** trace for exactly
  the same deployment and reset may be carried. Report unsupported v1
  separately. Choose the joint change with greatest minimum supported gain,
  breaking ties in increasing coefficient order. Report if controller-only
  suffices. Include a 20 mm park command, extra support cost, missing
  commissioning information and interruption. In a separate live run
  submit the winner, then 80 mm lift on the actual admitted configuration.
  If no joint candidate qualifies keep the original. Recheck the resulting
  head against its predecessor and root on new pairs (seed 51071 at 180 g,
  51083 at 220 g) only after selection. Record any failure without tuning.
  These are finite, declared conditions. Replay exposes the frame.

I expect seconds per episode and minutes for the crossed comparison. Equal
decisions and equal acquisitions with ordinary dependency tracking refute
any unique selection or acquisition advantage here. Charge retries and
report human and physical costs as unknown. Preserve historical v1 review.

## What I took from prior work

I read the [backup assumption in Holzapfel et al.](https://proceedings.mlr.press/v242/holzapfel24a/holzapfel24a.pdf)
and the [viability formulation in Heim et al.](https://proceedings.mlr.press/v100/heim20a/heim20a.pdf).
I cannot assume the old controller still works in every contact mode.
[RAYA's project demonstrations](https://raya-control.github.io/) already test
recovery under friction loss. My narrower question concerns preserving a
particular next operation. I use the [imperfect-information strategy
criterion](https://arxiv.org/abs/0706.2619) from the abstract when checking
whether indistinguishable installations need different commands. I did
not run those authors' implementations.

I took the finite service requirement and the task-relevant reference test
from my [CARTAN decisions](https://github.com/manfromnowhere143/cartan/tree/4fc3d1724b698cc6f529bf50982c89def6ead1ae/research/decisions).
The [support comparison](https://github.com/manfromnowhere143/cartan/blob/4fc3d1724b698cc6f529bf50982c89def6ead1ae/research/foundations/physical-support/RESULT.md)
lost an apparent advantage against a stronger conventional design. I keep a
software-only arm here. The [earlier phase test](../../../../experiments/ricci_phase03/RESULTS.md)
lost individual completions despite an aggregate gain. I therefore protect
each pair. The [solver study](../../../../experiments/ricci_numerics04/RESULTS.md)
also separates solver accuracy from task completion. I keep the original
solver and report the consequences. No general viability theorem, autonomous
installation, physical validation or population estimate is at stake.
