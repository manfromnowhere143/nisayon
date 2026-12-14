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

## What happened on the running clock

I ran the G1 task from reset, then repeated it outside the checkout with
the example and an installed engine wheel. Both runs matched the pinned
control through 532 intervals, including sensor identities, integration
states and applied torques. Both ended at the third refusal. Issuing a
fallback does not restore task progress.

At 528 the serial receiver completed a healthy exchange in 3.251 ms.
I then held the proposal for 67.849 ms from the next handoff. The
installed run held it for 67.823 ms. The lower limit was 62.930 ms.
The actual release of the withheld message depended on host scheduling.
The next two commands were due 40 and 60 ms after the first release.
Even with zero processing cost after the hold, a serial exchange that
waits for the proposal cannot make either deadline. A receiver that can
abandon the request or process another input concurrently has a different
contract. I did not test those alternatives.

These numbers are milliseconds from **each scheduled release** to a
prepared fallback. Each pair gives the [source](outage.nisayon.zip) and
[installed](outage-installed.nisayon.zip) measurement. The common edge
is 20 ms inclusive. Input arrival delay counts against that period.

| Release | Input arrival | Serial receiver | Separate receiver | Inline |
| --- | ---: | ---: | ---: | ---: |
| 529 | 0 / 0 | 0.231 / 0.270 | 0.200 / 0.295 | 0.010 / 0.016 |
| 530 | 3.060 / 2.878 | **48.432 / 48.242** | 3.344 / 3.170 | 3.083 / 2.904 |
| 531 | 2.808 / 2.863 | **28.637 / 28.405** | 3.116 / 3.171 | 2.839 / 2.893 |

The serial receiver prepared the first fallback before waiting. The
caller saw it after **68.285 ms** in the source run. At 530 and 531
even local preparation was too late. Giving the fallback its own input
path preserved the three preparation opportunities. Inline computation
on the input path did too. I would start there if that input path can
stay available independently of the stalled work. This comparison gives
me no reason to require another process.

At each refusal the simulated supervisor clips the last admitted torque
minus 1.5 times the current joint velocity to the joint limits. Substituting
the velocity at 529 changed every joint entry at both subsequent releases.
The largest absolute differences were 0.02495 and 0.33185 N·m respectively.
That is a command difference. I did not apply those stale commands to a
second plant. The third proposed fallback has no subsequent integration
interval in this episode.

## A second look at the policy

The old call at 529 returned a solved primary point without a numerical
retry. It took 54.054 ms. I recorded 529 policy calls in each new trial.
The corresponding call took 2.499 ms elapsed and 2.492 ms of calling
thread CPU in the source run. The installed pair was 3.053 and 3.042 ms.
The longest policy intervals were 11.572 and 11.022 ms. Neither run
repeated the long call. These samples cannot identify its cause.

The [producer](../../../../examples/qualification/actuator_receipt/outage.py)
paces three releases on a shared host clock. The driver provides the
sensor stream and deliberately withholds a message. It does not suspend
the entire host. The normal receiver waits on the proposal. The second
process receives only fallback inputs. Both use the [same receiver code](../../../../examples/qualification/actuator_receipt/receiver.py).
I measured the inline result first, then communicated with the two
processes. Timing differences include that ordering. The driver keeps
the serial inputs until it drains the withheld request. The independent
path still relies on this driver for sensing and the last admitted torque.

The [reader](../../../../examples/qualification/actuator_receipt/availability.py)
checks the shared workload, input identity, preparation, reply, CPU
intervals and original task. Host timestamps, sensor capture and the
simulator remain trusted. All three paths observe one simulated trajectory
per run. The original supervisor supplies the actual simulated torques.
There is no observed physical latch or availability result for a failed
sensor source. Both resets were exposed. Confirmation stays closed.

```sh
uv run --frozen python -m examples.qualification.actuator_receipt.review --outage
```

[Execution instructions](../../../../examples/qualification/actuator_receipt/README.md#block-a-proposal) · [Source, cost and checks](outage.json) · [Architecture](../../../ARCHITECTURE.md#which-input-reaches-the-fallback)
