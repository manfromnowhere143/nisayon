# Can the fallback see the next observation?

14 December 2026 · Decision before the outage run

The [180 g workload](WORKLOAD.md) requires three successive fallback
commands. At 529 the sender took 62,929,583 ns. The [receiver](../../../../examples/qualification/actuator_receipt/receiver.py)
prepared a command before waiting for the proposal. Once waiting, it
could not read the next header. The simulation advanced after that wait
and supplied a new velocity at every logical release. I want to check
whether each of those torques can be ready on one running software clock.

The [ROS 2 control manager](https://control.ros.org/rolling/doc/ros2_control/controller_manager/doc/userdoc.html)
documents the dependence of fallback activation on available interfaces.
Its [asynchronous controller guide](https://control.ros.org/rolling/doc/ros2_control/controller_manager/doc/running_controllers_asynchronously.html)
describes isolating slow updates. I read those interfaces and scheduling
rules. I did not run ROS 2. A blocked input differs from an explicit
failure return. A simple comparator here is to compute the bounded
fallback directly where the sensor input arrives.

## Fixed comparison

Reintegrate the full receiver workload for stall/2 from reset. Require
the same sensor, state, applied torque, original obligation and terminal
history as workload trial 3. Pace only the three affected releases at
20 ms from a common origin. Keep absolute deadlines even if the host
arrives late. Retain the preceding healthy exchange. On 529 withhold
the primary proposal until at least the observed sender duration has
elapsed. This is a deliberate communication fault placed before the
proposal. It does not reconstruct the cause of the old timing sample.

Give identical current inputs to an inline computation and to a separate
copy of the existing receiver that only prepares fallbacks. Keep the
serial path waiting for the proposal and charge delivery of queued
headers after it returns. Credit a local receiver at preparation, even
if no reply is visible outside. Also measure when the caller sees the
reply. Check all 29 torques against the independent native supervisor
at each refusal. Hold the last admitted torque fixed. Compare using a
stale velocity as a diagnostic. Count missing edges, including any misses
on the new paths. An extra process earns no preference over an equally
capable inline calculation. A missed edge withholds that path's evidence
for the recorded command sequence. The simulation keeps its prescribed
supervisor and yields no alternate physical outcome for a missing command.

Record the elapsed and [thread CPU](https://docs.python.org/3.12/library/time.html#time.thread_time_ns)
interval of each new policy call. A difference can include blocking or
descheduling. These measurements cannot attribute the historical 54.05 ms
call. No retry ran on that release in the source history. A successful
fallback check still leaves the third refusal, device latch, independent
sensor supply, physical recovery and timing qualification open.
