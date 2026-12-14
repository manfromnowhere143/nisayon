# What did the intermediate packet contribute?

14 December 2026 · Diagnostic plan after the [installed repeat](INSTALL.md).
This comparison uses only exposed conditions. It cannot reopen confirmation.

Processing the sample at release 176 changed the outcome after the miss
at 175. Calling that a contact effect would be premature. The
[filter](../../../../experiments/ricci_brain01/ricci_brain/estimator.py)
first integrates angular velocity and specific force and advances its
covariance. Then it evaluates foot kinematics, loading and innovations.
Skipping the update also changes how long the **next** inertial sample
is integrated, from 20 to 40 ms here.

[Hartley et al.](https://arxiv.org/pdf/1904.09251) separate inertial
propagation from kinematic updates. [Dellaert et al., May 2026](https://arxiv.org/pdf/2605.23100v1)
compare lower-rate contact updates, simultaneous corrections and fixed-lag
smoothing. I read the propagation model in the first paper and the
estimator designs in the second. Neither evaluates a skipped command
in this controller. A new estimator would change the prefix and introduce
a different cost. I will interrupt the original error-state filter at
its own boundary. I retain its previous contact flags and positions
when omitting the correction. Invalidating a foot measurement instead
would also reset contact memory.

## Test before inspecting the new trajectories

Use every one of the four [observation histories](OBSERVATION.md) with
time remaining after the missed job. Preserve the skip schedule, earlier
misses, warm start, supervisory memory and two temporary commands.
At the skipped release mark the packet seen in every arm. Rotate this
order by one position per history.

1. **Stamp** leaves the filter unchanged.
2. **Held** advances to this acquisition time using the preceding packet's
   gyro and specific force. Stop before foot kinematics.
3. **Current** uses this packet's inertial values. Stop at the same point.
4. **Full** runs the whole filter including the ordinary contact stage.

Use the real latched packet for the supervisor in every arm. No arm
updates the landing logic or runs a solver at the skipped release.
Reacquire each trajectory from reset. Require the original prefix through
the interval before the first possible changed actuation. Require stamp
and full to reproduce their original trajectories. A failed control
withholds attribution. Record the filter state, both inertial inputs,
which one was used, time, first torque and state differences, every
task and service outcome, and charged wall and CPU time.

My hypothesis is that current propagation alone preserves completion
at 175. A loss there refutes it. If held also finishes, a fresh inertial
value is unnecessary for that particular completion under this
intervention. Check task preservation on all four. Any loss against
full rules out a substitute on this panel. Test exact trajectory
agreement separately. Equivalence of task decisions would not imply
equivalence of actions or of latent estimates.

Use imposed service times as in the original study. Compare the actual
cost of validation, input selection and update including local control
transfer against the leftover time. Report any excess even on a
successful trajectory. These samples exclude dispatch, recording,
transport and sensing. They cannot support a deadline guarantee.
Use the original supervisor, service obligations and numerical tests.
No hardware, solver promotion, parameter search or new terminal inputs.
