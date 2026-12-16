# Can the receiver use a sample before the driver reads it?

16 December 2026 · N127 · Ricci Brain · measured timing in a G1 simulation

**Two simulations made the same motion. Only one had a command ready
at every deadline.** At job 325 the receiver could either wait for
the observation driver or read the same joint velocities directly.
The first fallback arrived at 24.774 ms. The second was ready at
2.215 ms. The deadline was 20 ms.

The [preceding study](../ricci_service/README.md) showed that a worker
could miss its deadline while the driver still supplied a backup.
Here I delayed the driver itself. I wanted to know which part of that
earlier result depended on having an uninterrupted path to the input.

[Inspect the pair](#inspect-the-pair) · [All measurements](MEASUREMENTS.md) ·
[Design fixed before acquisition](PLAN.md) · [Reproduction](REPRODUCE.md)

![All 45 attempts. Direct access covered every 22 ms driver challenge. Ordinary and worker-delay comparisons also include direct stops.](availability.svg)

**Keep the existing controller and fallback.** Direct access covered
the intended driver delay on all three exposed resets. It also lost
three comparisons against each alternative elsewhere. The losses
occurred outside the laptop's sleep windows. The [decision rule](PLAN.md#decisions-fixed-before-measurement)
required the gain without those losses.

## Three ways to deliver one fallback

The controller operates on a 20 ms period. For each joint the backup
subtracts 1.5 times current joint velocity from the last admitted
torque, subject to the existing torque limits. Each route calculates
it once. The ordinary OSQP worker, its digest receipt, numerical
memory, contact estimator and three-refusal limit stay in place.

| Route | Who computes the backup? | What must arrive first? |
|---|---|---|
| Inline | Observation driver | The receiver needs the driver's returned torque. |
| Relay | Receiver | The receiver waits for the driver's returned sample. |
| Direct | Receiver | The simulated source supplies the same sample directly. |

The driver and worker have separate processes. The receiver and
simulated source share the plant process. All routes use the same
machine, sensor stream and reference dynamics. The added driver socket
makes this a new comparison. Direct access bypasses only that driver.

For each release, the [receiver](port.py) accepts a checked worker
command published by the inclusive deadline, then a timely backup
if the worker has none. The startup seed is explicit. Subsequent
backups require current, valid encoders. The [recorded choice](reader.py)
is empty if neither candidate qualifies. To preserve the old diagnostic
task, the simulation then waits for the backup. That wait permanently
disqualifies the run from passing both tests.

## Inspect the pair

From the repository root, after `uv sync --frozen`, use `PYTHONPATH=src`.

```python
from experiments.ricci_receiver.reader import Archive

archive = Archive.published()
relay = archive.interval(15, 325)
direct = archive.interval(17, 325)
assert relay["encoder_stamp"] == direct["encoder_stamp"]
assert relay["backup_nm"] == direct["backup_nm"]
assert relay["qualified"] is None
assert direct["choice"] == "backup"
assert relay["simulated_selection"] == direct["simulated_selection"]
assert direct["measured_motor_torque"] is None
```

The simulated sample was acquired 4 ms before the release. The
following clock starts at the scheduled host release. Both drivers
were instructed to begin reading no earlier than 22 ms.

| Event after release | Relay, trial 15 | Direct, trial 17 |
|---|---:|---:|
| Source released sample | 0.813 ms | 2.046 ms |
| Driver began reading | 24.027 ms | 31.151 ms |
| Receiver published backup | 24.774 ms | 2.215 ms |
| Qualified at 20 ms | None | Backup |
| Next simulated input latched | 24.869 ms | 21.790 ms |

The direct route latched the input before the driver's read. It still
latched after the 20 ms edge. Both histories match through 800
observations, selected commands, applied inputs, simulated actuator
forces and physical states. An output device with its own clock would
require its own measurement.

## Where the change helped

* With the driver held to 22 ms, direct passed both tests on **3/3**
  resets. Inline and relay each passed both on **0/3**. Both other
  paths necessarily waited for the driver. Inline still finished the
  simulated job three times. The observed gain over inline was
  availability, with no additional task completion.
* With the common source withheld, all eight attempts that reached
  the challenge had empty slots. One stopped earlier. Direct access
  cannot make a missing sample arrive.
* In ordinary trial 7 the simulation completed integration at 7.494 ms
  on job 489. The receiver sealed the slot at 42.061 ms. By then job
  490's deadline had passed. Jobs 490 and 491 had empty slots. A
  timely backup at 492 could not avert the third consecutive refusal.
  The timestamps locate the delay. They leave its cause open.

Of 45 measured attempts, **31 finished** setdown, withdrawal and
inspection. **17 also had a qualified command at every deadline.**
All 14 stops remain unresolved. Three [overlapped system sleep](MEASUREMENTS.md#interruption-record).
The remaining 42 attempts include all 17 joint passes and 11 stops.
The [paired results](MEASUREMENTS.md#pair-the-attempts-by-reset)
retain all starts, including five that ended before the designated
job. Three exposed resets cannot establish general performance.

## Does a missed command still update the controller?

A late reply and a missing call can produce the same immediate
fallback. A completed call also updates the estimator and the primal
vector used to initialize the next solve. I [changed only this
schedule](CALENDAR.md) on each reset and regenerated the trajectories.
The two branches matched through the fallback and its next application.
On all three resets the carried primal, estimate and selected torque
first differed one job after the miss. The drive and physics differed
one interval later, then the next observation. All [nine controlled
services](evidence/calendar.json) finished. Their first two schedules
per reset reproduce the earlier controls.

## Which late replies mattered?

Trial 9 had a qualified command at every release it reached. The worker
completed all its calls. Job 31 was deliberately late. Jobs 241 and
242 also arrived late. Much later, jobs 354–356 each produced a solved
result outside Ricci's per-row limit. The backup was available, but
the third consecutive refusal ended the service.

I [recomputed all eight subsets](LOSSES.md) of those three late replies
at each of two integration steps. Each step yielded **seven completions
out of eight**. The assignment that stopped changed. At 2 ms the
three-loss history reproduced the measured stop exactly. At 1 ms a
single late reply at 31 was enough to encounter the stop, while the
three-loss branch finished. All 24 one-reply comparisons had matching
prefixes. [Every assignment and first difference](evidence/losses.json)
is retained.

I then [rechecked the two schedules](evidence/refine.json) on the
existing integration grid. Sensor draws, controller rate, objective,
constraints and thresholds stayed fixed.

| Replies after the edge | 2 ms | 1 ms | 0.5 ms | 0.25 ms |
|---|---|---|---|---|
| 31 | Finished | Stopped at 350 | Finished | Finished |
| 31, 241, 242 | Stopped at 356 | Finished | Finished | Finished |

Both stops ended at the lower braking bound for right ankle roll.
At the measured step the final three row errors were 0.003276,
0.003193 and 0.003173 against a tolerance of 0.001. The probe
recomputed the violations in the original units. The finer steps
share the same contact model. These cases do not establish a physical
failure threshold or a benefit from losing more replies.

## Decision

Keep OSQP A, its acknowledgement and numerical memory, and the current
fallback. Leave N117 and hardware qualification separate. No fresh
confirmation seeds were consumed.

The next measurement should isolate the time between completing one
simulation step, closing its command slot and delivering the next
sample. A receiver that shares the stalled process can have a command
ready and still miss the next release. Compare it with a separately
scheduled receiver on the same source. Keep the same controller,
a common late-input control and the full-task requirement. Measure
suspension explicitly and retain every interrupted start.
