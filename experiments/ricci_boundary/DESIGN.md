# Dispatch, information and controller state

Engineering choices for S05 and S21–S25 · 15 December 2026
· Research cutoff 3 December 2026

## Hold the control problem fixed

The [preceding receiver](../ricci_timing/DESIGN.md) established a useful
distinction. An acceptable reply can arrive before the worker is free.
Use the same 150 g simulated G1 tray task, 4 ms sensor pipeline, 20 ms
period, velocity-sensitive local fallback and three-refusal limit.
One controller process and a serial receiver thread run concurrently
with ten 2 ms integration steps. A selected command acts one interval
later. We require the original task through 650, maintained setdown,
withdrawal over 715–725 and inspection over 790–800.

[Deadline-miss-aware synthesis](https://arxiv.org/abs/2608.18850v1)
compares methods that rely on different runtime information and
overrun semantics. [Adaptive handling via stochastic MPC](https://arxiv.org/abs/2610.18361v1)
makes the response to overruns part of a control optimization on
linear benchmarks. A stochastic model here would need support for a
distribution of delays and resulting contact transitions. We have
deliberate disturbances and a small number of distinct schedules.
We can check every start subset, then evaluate the surviving choices
against the existing nonlinear simulation. None of these external
controllers was run on our task.

The [ECRTS study of bursts and recovery](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2021.15)
compares handling strategies on a physical pendulum as well as simulated
systems. That work motivates measuring performance after a miss.
The [ROS 2 asynchronous controller](https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/running_controllers_asynchronously.html)
can reuse an earlier result. Changing to that rule here would also
change what is applied during a missed update. Keep the fallback fixed
and compare release-time starts, a pending input, deliberate omissions
and their combination. A queue entry can expire without ever reaching
the worker.

## Clocks and what can be known

The original worker has one blocking wait on an absolute target.
[Python's timer specification](https://docs.python.org/3.12/library/time.html#time.sleep)
permits arbitrary additional delay from scheduling. For [the comparison](PLAN.md)
we bind the previously tested staged wait and a minimum duration to a
private function using the original worker's code. The driver and worker
each have a separate timer. The driver always uses the same staged wait.
No spin at the deadline, priority change, second policy, canceled computation
or extra deadline margin. The background process hashes the same 235,263
bytes repeatedly. One such process exercises CPU and memory on this host.
It does not model worst-case contention or isolate the computer.

A nominal release is R and the inclusive validation deadline is R + 20 ms.
A pending input must start strictly before that edge. For example, when
a late job begins at release 229 and availability returns 41.5 ms after
that nominal release, 230 has expired. Release 231 still has 18.5 ms
of possible service. The immediate rule requires observed availability
at the release itself. The queue may use that remaining time. No old
observation acquires a new deadline.

[Online algorithms with advice](https://doi.org/10.1145/3056461)
ask how much advance information is needed for a specified performance
criterion. [Partially observable safety games](https://arxiv.org/abs/2611.36583v1)
address choices when the observed state can conceal a relevant distinction.
Apply that perspective to fifteen possible pairs. A policy can split its
set of possibilities only after receiving a distinguishing observation.
A skipped call reveals nothing. This finite model permits explicit
enumeration. Symbolic state compression is unnecessary at this size.

The [tree solver](advice.py) decides whether one policy can handle a
group of pairs. A live decision can omit the job, or run it and require
a successful continuation for every possible observation. While busy
only omission is possible. The terminal check extends past the window
until ordinary service can resume. Histories use a dot for omission,
a plus for a timely result and a minus for a late one. A message
contains a policy identifier. The same policy serves every pair
assigned that identifier.

The [separate checker](certificate.py) enumerates 64 exact start subsets
per pair per dispatch rule at the slowest allowed endpoints. For any
pair of successful paths, common observation prefixes must choose the
same action. If no such paths exist the two schedules require different
messages. A set of mutually incompatible pairs gives a lower bound.
A verified set of dispatch trees gives the matching upper bound.
An arbitrary clock can convey extra information if delays encode the
future schedule. For the lower bound it suffices to choose identical
endpoint times for each job type, with no such leak.

These are counts of messages for a single fixed-length transmission
over a known finite family. They do not bound neural network size or
describe a physical communication channel. The dispatcher is given
the correct symbol by an experimental sender. A field implementation
would have to obtain evidence for it and pay for errors.

## Why an unissued command can matter

[OSQP accepts an initial primal solution](https://osqp.org/docs/interfaces/python.html#warm-start).
The [actual controller](../ricci_brain01/ricci_brain/control.py) builds
a fresh solver, loads its last successful solution and tests the returned
solution against unscaled constraints. A worker update also advances the
filter and other controller state. Discarding a late torque leaves those
updates intact. Sending the receiver's last applied decision back to
the worker does not rewind its estimate or optimization history.

The [diagnosis](CARRY.md) isolates the primal vector from that remaining
state. When transferring only that vector, an extra instance is driven
from reset by the same generated inputs. This avoids copying opaque
native objects. Discard the instance after transferring the vector.
Keep this operation offline. It has neither a measured live deadline
nor an established benefit across tasks.

## Verification boundary

The primary and message readers verify the pinned plans, source
identities, clock order, original edges, observation bindings, admission
and actuator order. The offline reader checks agreement with the
record. Native replay runs every begun controller call and generates
new observations from the evolving plant. It matches the recorded
reply, command, integration and simulated drive histories. Schedule
eligibility is supplied to replay after checking the recorded clocks.
No attempt is made to reproduce elapsed times or authenticate the host.

N120's acquisition files remain byte-identical. Local bindings of
private research functions isolate each intervention. They couple this
study to the pinned source version. Treat a version change as a new
qualification. No public listener, live session migration, hardware
control, or change to the original Python API is introduced.
