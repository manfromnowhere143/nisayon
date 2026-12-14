# A second observation of a held command

14 December 2026 · Planned before new G1 trajectories

[Two previous interruptions](../g1-latch-2026-12-14/README.md)
survived an installed repeat. Only the first pair disagreed across
three local integration steps. I use that pair at the original 2 ms
step. I want to know what accuracy distinguishes opposite decisions
if the actuator report itself is unavailable. The previous binary reader
requires an exact loss model and trusted moment sums.

## Fix the intervention

Use the 220 g reset and service history of retry 15 and 16. At interval
333 hold the original command and attenuate all 29 direct drives in
slots A = {1,2,5,6,7} or B = {1,3,4,5,8}. From reset run intact once,
then A and B in order at each loss of 25%, 50%, 75%, 87.5% and 100%.
Use the native motor gain for partial loss and the previous group switch
for full loss. Keep the original task predicates. Recompute every future
observation and action. Require the intact and two full-loss controls to
match the retained histories. Record failures without substituting trials.
The two endpoint results were known. No reserved answers or new
confirmation. I will report all levels even if only the old case falls.

Before running I selected motor index 7, the largest absolute component
of the pinned held command (about −44.13 N·m, generalized coordinate 13).
It is informative under a uniform change to the direct drives. It cannot
identify independent faults on other axes.

## Challenge the signal

Compare direct ordered actuator force against an observer using the
mass matrix row, acceleration, bias, passive and constraint forces.
Require zero external applied loads. The second calculation cannot read
the command, loss selector or actuator arrays. Normalize afterward
against the frozen nonzero reference. Retain each input and check
agreement to one part per million of requested torque at all ten slots.
A seven-step setup check on the reset model exercised the gain settings.
It supplied no tray outcome.

The [MuJoCo dynamics](https://mujoco.readthedocs.io/en/3.3.2/computation/index.html)
and [3.3.2 implementation](https://github.com/google-deepmind/mujoco/blob/3.3.2/src/engine/engine_forward.c#L505-L512)
give the balance relation. The two readings share dynamics, model and
time. Losing that shared source removes both. A sensor that measures
actual hardware response has yet to be qualified.

## Fix the measurement question

Use eight interior slot centers on a separate nominal clock with two
shared-event markers at the boundaries. Compare exact timing, marker
half-widths of 999,999 ns, 1 ms and 2 ms, and a rate bound of 100 parts
per million. These are constructed observation errors on the retained
forces. Interpret slots as left-closed, right-open and test boundary
equality. Keep one affine clock throughout each candidate explanation.
Compare exact joint feasibility, independent timestamp intervals and
an exact constant-offset control. Test missing channels and one arbitrary
bad reading. Charge the observations, including the markers.

I will measure the smallest worst-case distance between **opposite
outcomes** and the minimum observations that preserve a decision.
If two possibilities produce the same record at a given error allowance,
show the record. If the common-clock analysis buys nothing over the
simpler bound, keep that result. A task label applies only within the
enumerated family and frozen numerical model. No extrapolation between
loss levels. An outside capture cannot establish its own applicability.

The [set separation principle](https://web.mit.edu/braatzgroup/input_design_for_guaranteed_fault_diagnosis_using_zonotopes.pdf)
and [redundancy under corrupted measurements](https://www.damtp.cam.ac.uk/user/hf323/security_cdc2012.pdf)
are established. I inspected the authors' output-set and support arguments.
I use finite enumeration here. Neither external implementation nor its
theorem about a different system is an evaluation of this controller.

## Scope of the decision, added after acquisition

The subsequent review request fixes the initial decision family at ten
binary slots. I kept all eleven integrations. The eight partial losses
test refusal of an unsupported observation. They add no binary task
labels. I report the descriptive separation among the eleven force
traces separately. The finite task comparison uses the original 19
labels, including the second pair only at its original 2 ms setting.
The check at 1,000,001 ns follows up the observed change at 1 ms.
It was added after the planned four widths. All widths describe
constructed timing uncertainty on exposed trajectories.
