# Can an earlier decision save the next command?

16 December 2026 · N128 · Ricci Brain · three exposed G1 simulation resets

**Keep the staged wait and OSQP A.** Removing one preliminary sleep
won none of ten comparisons, lost one and tied nine. All four pairs
without the timing probes tied. No ordinary pair showed the repeated
first loss required to test a separately scheduled receiver.

In the clearest example the simulator had the next sample in its queue
at **5.305 ms**. The controller could only read it after the loop
ran again. A deliberate hold kept the next backup from reaching the
receiver until **49.153 ms**. Its deadline was 40 ms. The tray still
reached the end of inspection.

[Plan](PLAN.md) · [Every attempt](MEASUREMENTS.md) · [Reproduce](REPRODUCE.md) · [Assessment](evidence/assessment.json) · [Raw index](evidence/measured/index.json)

![Two waits under ordinary execution and three deliberate holds. The next backup crosses 40 ms in all six held runs.](timing.svg)

## What happened to job 490?

I started with [N127](../ricci_receiver/README.md). In trial 7, job
489 already had both commands by 5.626375 ms. Integration ended at
7.493875 ms and the port sealed at 42.060750 ms. Of the 34.566875 ms
between them, 12.506125 ms belonged to the scheduled wait. That leaves
**22.060750 ms** after both prerequisites.

Two possible returns, 20.010000 ms and 42.050750 ms, fit the same
publications, integration finish and seal. They leave 22.050750 ms
and 0.010000 ms respectively before the seal. The old recording
cannot distinguish them. The next sample was retrieved by 58.394208 ms
from job 489. Jobs 490 and 491 had no qualified command. At 492 the
backup arrived in time, but the worker had again missed its start.
Three consecutive refusals stopped the simulation.

The [recount](prior.py) keeps all **45** earlier services. Of 52
empty slots, 19 were at the assigned release. The other 33 formed 19
runs. At eight onsets the preceding integration was already past the
missed job's deadline. Three crossed by seal, none between seal and
selection and eight later. Only 7/490 was both a first loss and a
seal crossing outside the three sleep windows. All 14 unresolved
stops stay in the N127 result, including trials 26–28. Excluding
those three leaves 31 tasks and 17 with coverage among 42 starts.
Trials 22 and 25–28 never reached their assigned challenge.

For trial 24, integration at job 197 took the loop to 42.590167 ms.
The next deadline passed, yet service finished. Trial 34 reached
62.861583 ms at job 724, missed 725 and 726 and stopped. Neither
record times the earlier queue append. For both, even immediate
closure after integration was too late to make the next read on
this loop.

## What the new clocks saw

Each release keeps its own absolute 20 ms deadline. I measured queue
append, wait return, lock request, acquisition and selection separately.
A valid publication at the edge counts if it preceded closure. A late
backup can continue the simulated motion after coverage is lost.

| Trials | Intervention | Next sample queued, ms | Next backup published, ms | First empty job |
|---|---|---:|---:|---:|
| 9 / 8 | Ordinary block 7 | 5.169 / 5.284 | 20.586 / 20.812 | Neither |
| 17 / 16 | Hold at wait return | 5.370 / 5.275 | 47.647 / 47.832 | 490 |
| 18 / 19 | Hold before capture | 47.466 / 45.058 | 49.260 / 46.830 | 198 |
| 21 / 20 | Hold after queueing | 5.305 / 5.771 | 49.153 / 49.024 | 725 |

Times start at the assigned release. The two-sleep plan appears first.
The hold targeted at least 42 ms on the same resource in both arms.
Actual hold returns ranged from 44.564 to 47.033 ms. After the two
plant holds, the loop reached the wait past its edge and made no
preliminary sleep. The colors in the plot refer to the **next** deadline.

At job 489 in trial 17 the final wait ended at 20.018250 ms, the
hold ended at 47.030542 ms and the wait returned at 47.036709 ms.
The lock request, acquisition and seal followed at 47.045625,
47.047709 and 47.049459 ms. Jobs 491 and 492 got worker commands.
Both delayed-return histories finished. Their commands had already
diverged at 374, before the hold. Treat them as two demonstrations
of the ordering. Neither recreated the full N127 trial 7 prefix.

The shorter wait with and without that hold (8 and 16) matched through
the assigned input. The first changed command was 490. Both before-capture
runs matched their ordinary controls through 197. The two after-queue
runs matched each other through 724. They differ from N127 trial 34
starting at 31, where the earlier study delayed a worker. The
[diagnostic comparisons](report.py) preserve the failed matches too.

**The spontaneous 22 ms excess did not recur.** The largest excess
outside the forced holds was 11.767 ms in uninstrumented trial 4.
At the next job, 705, source release was the first backup-path stamp
past the deadline. In traced trial 5, job 21, the wait returned at
22.666 ms. Another 1.804 ms passed before the request and 0.007 ms
from request to acquisition. The first empty slot was 22. No recorded
ordinary first loss supports moving the seal to a different process.
A wall-time gap alone cannot identify a scheduler state.

## What changed service?

All 40 starts count. **36 finished through withdrawal and inspection,
22 also had a command at every deadline, and four stopped unresolved.**
Nineteen slots were empty in 17 runs, with a maximum length of two.
The 30,087 releases are dependent. There is no independent-trial
reliability estimate here.

| Comparison | Starts | Reached | Qualified slots | Worker vetoes | Late validations | Missed starts | Stops | Task | Task and coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Observer off | 4 | 4 | 2,452/2,455 | 6 | 5 | 6 | 2 | 2 | 2 |
| Observer on | 4 | 3 | 2,422/2,424 | 8 | 9 | 2 | 1 | 3 | 3 |
| Staged wait | 10 | 10 | 7,995/8,000 | 16 | 5 | 6 | 0 | 10 | 5 |
| One preliminary sleep | 10 | 10 | 7,603/7,608 | 16 | 5 | 7 | 1 | 9 | 4 |
| Shared input ≥ 22 ms | 2 | 2 | 1,598/1,600 | 5 | 0 | 2 | 0 | 2 | 0 |
| Shared input ≥ 15 ms | 2 | 2 | 1,598/1,600 | 2 | 1 | 2 | 0 | 2 | 0 |
| Staged without probes | 4 | 4 | 3,200/3,200 | 9 | 2 | 0 | 0 | 4 | 4 |
| One sleep without probes | 4 | 4 | 3,200/3,200 | 9 | 2 | 0 | 0 | 4 | 4 |

Worker vetoes include 40 expected startup refusals without a sensor
packet. The 25 missed starts comprise 24 never submitted and one
expired in the queue. The guard counts three consecutive selections
without worker acceptance even when each has a valid backup.

* Trial 4 lost job 705. The queue expired at 706 and 707 never started.
  Trial 5 stopped at 23 before the assigned delay at 31. Trial 7 lost
  144 and 145, then used a backup at 146. All three were observer
  controls. Their measured histories preclude assuming a neutral probe.
* Trial 12 had **no empty slot**. The worker validated jobs 405 and
  407 at 39.093 and 28.871 ms. Job 406 never started. The three backups
  ended service. Trial 13 agreed through the input at 405, issued a
  worker command there and finished. The input changed at 406 and
  the observation at 407. This loss counts against the shorter wait.
  It does not isolate the cause of the late computation.
* In the earlier N127 trial 9, late validations at 31, 241 and 242
  preceded timely vetoes at 345 and 354–356. The port always held a
  command. [Removing late replies](../ricci_receiver/LOSSES.md) gave
  different failed schedules at 2 ms (31, 241, 242) and 1 ms (31 only).
  Both finished at 0.5 and 0.25 ms. N128 has no claimed rescue to
  advance to that test.

### Delaying the driver and delaying the source

Direct access published backups at 0.573 and 1.149 ms with the
driver delayed to at least 22 ms. The corresponding relays published
at 27.568 and 25.943 ms. In trials 23 and 24 all 800 simulated inputs
and motions matched despite different coverage, as in N127 trials
17 and 15. Both shared-source holds at 325 left the port empty.

In a separate comparison I moved the source target from 22 to 15 ms.
Both earlier targets were reached, yet **neither produced a timely
input**. Trials 29 and 30 actually released at 22.088 and 21.537 ms.
The late targets released at 24.504 and 24.595 ms. The earlier arm
uses a single absolute wait and the later one uses staged waiting.
That implementation difference and the missed time budget prevent
attributing an effect to the target alone. No stale value was admitted.

### Correction to the frozen score

I alternated the order of the arms. My [frozen evaluation](rules.py)
subtracted the first execution from the second, including when the
reference ran second. This reverses the sign for trial 12 versus 13
and inverts some cost ratios. The raw output remains under
`decision.frozen_chronology`. The [corrected calculation](contrasts.py)
uses treatment identity. The original retention check passed in error.
It fails after correction. **Both decisions stay closed** because
trial 5 missed its exposure and no gain repeated without probes.

Seventeen pairs matched through the assigned observation and applied
input, including the prior numerical and estimator records. The other
three first changed the command at 16 (4/5), 374 (16/17) and 17
(30/31). No replacements. The [tables](MEASUREMENTS.md) retain every
comparison. The observer changed the recorded result in one pair.
The four uninstrumented comparisons all agreed through the final
command. They provide no evidence for a repeatable gain.

## Cost and decision boundary

The four [runner receipts](evidence/power.json) span 851.14 s of
execution. Measurement used 666.04 s elapsed and 384.63 s of process
CPU including the children. Setup took 57.24 s and drain 4.50 s.
The largest parent-plus-child peak statistic was 1,415.4 MiB.
There were 30,087 driver exchanges and 30,062 worker handshakes.
Recovery to the next qualified publication took 7.705–37.654 ms
from a first missed deadline where observed. One terminal burst had
no recovery. See [per-trial costs](MEASUREMENTS.md) for the tails.

| Candidate / reference | Median CPU per release ratio | Elapsed per release | Peak memory |
|---|---:|---:|---:|
| Observed / original | 0.987 | 0.994 | 1.001 |
| One sleep / staged, observed | 1.005 | 1.000 | 1.001 |
| Earlier / later source target | 1.005 | 1.002 | 0.994 |
| One sleep / staged, minimal | 1.004 | 0.999 | 0.992 |

The scheduling ratios passed the 1.10 ceiling. Different stop times
and host conditions limit any estimate of observer overhead. On the
two ordinary observer pairs the median excess rose from 26.125 to
35.959 µs and from 25.375 to 37.542 µs. The 609,170 probes lost no
events. Four brackets exceeded 50 µs and remain flagged at 1/229,
5/22, 15/732 and 20/684. No power transition overlapped a run.
Continuous-minus-monotonic changes stayed between −5.875 and
10.167 µs. Kernel thread states were unavailable.

[Native replay](evidence/replay.json) and a [second reconstruction](evidence/repeat.json)
matched all histories through their recorded endpoints. They took
101.91 and 101.27 s, with 290.85 and 289.63 s of child task CPU.
They verify command and motion histories under the recorded dispatch
calendar. A device latch, motor output and independent owner value
remain separate questions. N117 is unchanged.

**What would change the decision?** First demonstrate actual fresh
delivery inside the budget using the same wait implementation on both
source targets. Record entry, requested edge, return, validation and
publication. A separate receiver still needs a spontaneous matched
first loss under both waits and a path that can release the fresh
sample in time. A replacement must preserve complete services and
repeat the gain without probes. These exposed resets cannot confirm
a controller change.
