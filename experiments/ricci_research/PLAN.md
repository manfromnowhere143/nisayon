# Would measuring the finger change what we can do?

15 December 2026 · Exposed development plan before simulation · [Design review](DESIGN.md)

**Keep the supported fixture and a fixed finger unless the experiment rules
them out.** A longer lever might reach the second switch and lose the
force to press the first. A positioning slide or better use of the existing
sensor might recover both. Start there before paying for active extension.

## Two distinct checks

1. Can another program call the actual Brain 01 G1 policy, reconstruct
   its decision state from reset and repeat its commands? Compare the
   deterministic fields of every row with the unchanged closed loop on
   ordinary, compound and deadline histories. Require the original applied
   sequence and a separate physics and sensor replay. Include the three
   consecutive refusals. Record host cost outside the modeled clock.
   This is an interface test. Preserve the failed controller changes and
   distinct receiver and applied-drive evidence.
2. What decision would require different hardware? Use an independent
   horizontal, supported, hinged finger with a projecting round tip on a
   linear stage and a spring-return button. Its controller receives only
   encoders, button travel and a task clock. Test the **same** positions
   and feedback on each finger. The G1 tray uses a fixture. It provides
   no answer for this contact.

## Frozen primary comparison

| Factor | Values |
| --- | --- |
| Pivot to tip | 60, 70, 80 mm, fixed at reset |
| Job known before dispatch | Retain 60 mm at 420 N/m, add 80 mm at 180 N/m |
| Unknown fixture error | −1 or +1 mm along the rail |
| Contact friction | 0.2 or 0.7 |
| Stage actions | −20 through +20 mm in 5 mm increments, including no move |
| Hinge actions | 0.18, 0.21 or 0.24 rad position servo, or travel feedback from 0.24 rad |
| Resolution | 1 ms and 0.5 ms native steps, same 2 ms command interval and one-interval delay |

Use a 4 mm spherical tip, a 12 mm wide face and a 4 mm initial gap.
The 0.18 N m hinge limit provides a simple static check. For a normal
force perpendicular to a horizontal moment arm of length L, the retained
job needs 420 × 0.006 × L N m just for the spring at threshold. At
60 and 80 mm this gives 0.1512 and 0.2016 N m. Contact orientation,
friction and acceleration can change that comparison. Simulate the motion.

Each reset starts centered at rest. Allow 250 ms for the slide. Press,
withdraw, press again and withdraw without resetting. Use the minimum
travel at **all native sample endpoints** from 500 to 600 ms and from
1250 to 1350 ms, inclusive. Require at least 6 mm in both windows, at
most 11 mm throughout, return within 0.5 mm of rest and hinge within
0.02 rad in both 900–1000 and 1650–1750 ms windows, then return the
stage within 0.5 mm of home and remain clear at 2000 ms. Keep first
contact, threshold time, travel, actuator work, saturation and support
costs. No interpolation to a continuous guarantee. Retain every failure.
Numerical warnings or incomplete assignments invalidate the comparison.

## Decision rule

Cross all 1,728 cells from reset. An action is a particular servo and
offset. Require both resolutions, both errors and both frictions for each
job and length. Report any resolution flips. Compare staying put, the
best fixed length with ordinary repositioning, and the optimistic ceiling
from picking a length separately for each job with a free reset. Distinguish
keeping one servo from also changing it. A tie leaves extension unjustified.
A gap licenses only a comparison of real transitions, including mechanism
mass, sensing, time, energy, reset, failure and the next operation.

For an unknown mounted length, require the same action across all compatible
lengths for each known job. Compare this with perfect identification.
Find the smallest symmetric gauge error that can leave **no** common
action, with an explicit reading and conflicting lengths. If a single
length already has no passing action, perfect sensing cannot suffice.
Report results per job and for the retained pair. Search all contiguous
length ranges. Check the answers against direct enumeration of gauge
readings and the existing finite predictive reader. The presumed length
menu is closed and illustrative. No physical population is sampled.

The dimensions, tolerances and timing are authored probes. No physical
specification, continuous length optimum, powered transition, learned
controller, safety, owner benefit or promotion follows. The existing
confirmation conditions and reserve remain closed.
