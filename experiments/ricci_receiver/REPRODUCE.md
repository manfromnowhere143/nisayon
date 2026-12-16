# Check the receiver experiment

Use the repository root. The [order and decision](PLAN.md), the
[measured packets](evidence/measured/index.json) and the
[follow-up](CALENDAR.md) have separate roles. The read-only Python
interface imports no simulator. The paced experiment needs the pinned
native runtime, the local Mac measurement commands and a quiet host.

## Read the measurements

```sh
uv sync --frozen
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
M=experiments.ricci_receiver
D=experiments/ricci_receiver
out="$(mktemp -d)"
.venv/bin/python -m "$M" --trial 15 --tick 325
.venv/bin/python -m "$M" --trial 17 --tick 325
.venv/bin/python -m "$M"
.venv/bin/python -m "$M.figure" "$out/availability.svg"
cmp "$out/availability.svg" "$D/availability.svg"
```

Trial and tick numbers start at zero. The first two commands show the
same exposed reset with the driver held until at least 22 ms. Compare
the receiver's `publication_ns` and `qualified` fields. Inspect
`simulated_selection` separately. The simulator can wait for an
unqualified backup even though the receiver has already recorded an
empty slot. The next simulated input is absent at the end of a history.
Measured motor torque is always absent.

The [reader](reader.py) checks the [pinned digests](pins.py), enrollment,
source identities, selected packet, clocks, worker messages, feedback,
candidate hashes and next input. It expands sample times and validity
from a matching native witness. The complete check streams every packet,
reruns the [frozen score](score.py) and compares the entire
[assessment](evidence/assessment.json). The [clock diagnostics](review.py)
and controlled history matches were added after the design was fixed.
The binding depends on the published sources and hashes. It cannot prove
that the host recorded a true physical event.

## The laptop slept during acquisition

This check was added after measurement. The [host record](evidence/host.json)
retains the original start and completion file modification times, the
six relevant Sleep, DarkWake and Wake events from `pmset -g log`, and
the session receipts. The file windows include post-trial sampling
and compression. Timestamps from a new Git checkout cannot replace them.
The power report has one-second resolution. [The reader](review.py)
intersects each recorded file window with the interval from the Sleep
second through the end of the following wake second. It checks the
corresponding monotonic durations against the start and completion
records bound by the acquisition index.

The [CPython 3.12.13 source](https://raw.githubusercontent.com/python/cpython/v3.12.13/Python/pytime.c)
and `time.get_clock_info("monotonic")` identify `mach_absolute_time`.
[Apple documents](https://developer.apple.com/documentation/kernel/mach)
that this clock pauses during sleep. Thus the label `wall_seconds` in
the runner receipts does not cover all elapsed civil time. A power
transition overlapping a trial is evidence of interference. It does
not identify which command caused a stop. The separate sensitivity
count excludes overlapping file windows. The original score includes
every attempt.

## Recompute the histories

The [original bindings](evidence/measured/plan.json) include macOS 14.4
arm64, Python 3.12.13, MuJoCo 3.3.2, NumPy 1.26.4, SciPy 1.13.1,
OSQP 1.0.4 and PIQP 0.8.1. Only OSQP A controls the task. Use the
existing lock. The model fetch needs network access on a clean checkout.
Keep the shell variables above. Use new paths on each run.

```sh
N=experiments/ricci_numerics04/native
uv sync --project "$N" --frozen --python 3.12
P="$PWD/$N/.venv/bin/python"
"$P" -c 'from ricci_brain.model import fetch_reference; fetch_reference()'
"$P" -m pytest --import-mode=importlib -o addopts='' -q "$D"
index="$(.venv/bin/python -c 'from experiments.ricci_receiver.pins import INDEX; print(INDEX)')"
"$P" -m "$M.replay" "$D/evidence/measured" "$index" "$out/replay.json"
"$P" -m "$M.omission" "$out/calendar.json"
"$P" -m "$M.losses" "$out/losses.json"
"$P" -m "$M.refine" "$out/refine.json"
.venv/bin/python -m "$M" --repeat "$out/replay.json" "$out/calendar.json" \
  "$out/losses.json" "$out/refine.json" --out "$out/assessment.json"
cmp "$out/assessment.json" "$D/evidence/assessment.json"
```

[Native replay](replay.py) starts each plant and controller from reset.
It uses the recorded dispatch opportunities and timing decisions. It
checks every observation against a new sensor draw, reconstructs both
candidate payloads, checks the numerical and observer diagnostics, and
integrates the next motion. A matching prefix ending at a stop is a
successful reconstruction of that stop. Timing on the original host is
never remeasured by replay. Different numerical bindings can prevent
exact reconstruction.

The [nine diagnostic simulations](omission.py) have no host deadline
test. The timely and completed-late cases must reproduce the
[N126 histories](../ricci_service/evidence/screen/index.json). The third
schedule removes one worker update. The repeat check excludes elapsed
time and CPU time for the recomputation itself. Recorded timing, source
identity, schedule, history, task outcomes and interruptions must agree.

The [loss study](LOSSES.md) checks trial 9 against every subset of
its three late replies, restarting from reset at two physics steps.
The [refinement](refine.py) then follows the two schedules that stopped
across four step sizes, with N126's row probe. The 16 assignments
took 60.61 s elapsed and 112.95 s of child CPU. The eight refinement
runs took 34.87 s elapsed and 62.41 s of child CPU. These are
post-measurement diagnostics. The two sets overlap. Do not pool them
with the 45 original attempts.

## Collect a separate measurement

Use a new directory with at least 512 MiB free. Use battery power and
check the [preflight](acquire.py). Avoid overlapping builds, acquisition,
native replay and uploads. The first command samples a new balanced order
and creates the experiment directory. Leave the three sessions serial.
Stop on error, preserve every start and inspect any incomplete group
separately. An incomplete group cannot use the complete-cohort reader.

```sh
set -eu
folder="$out/new"
plan="$("$P" -m "$M.acquire" "$folder")"
for session in 0 1 2
do
  "$P" -m "$M.acquire" "$folder" --session "$session" --pin "$plan" > "$out/session-$session.log"
done
index="$(tail -1 "$out/session-2.log")"
"$P" -m "$M.replay" "$folder" "$index" "$out/new-replay.json" > "$out/replay.log"
witness="$(tail -1 "$out/replay.log")"
.venv/bin/python -m "$M" --acquisition "$folder" "$index" "$out/new-replay.json" "$witness" --out "$out/new-assessment.json"
```

Keep both digests with the run. A new run has its own replay witness
and no inherited trajectory matches. A new order on the same three
resets remains development evidence.

## Why these comparisons?

* [Vreman, Cervin and Maggio](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2021.15)
  examine control choices during bursts of missed deadlines. Their
  analysis and pendulum experiment give a reason to count runs of
  failures. This simulated G1 has different dynamics and stopping rules.
* [Logical execution time and data age](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2020.20)
  distinguish the output schedule from the age of its inputs. Here the
  fresh velocity must reach a particular computation and a particular
  slot. There is no schedulability proof. The [EtherCAT synchronization
  diagrams](https://infosys.beckhoff.com/content/1033/ethercatsystem/2469122443.html)
  illustrate why a host timestamp cannot establish a device's latch
  or output time. This study uses local sockets.
* [ros2_control asynchronous execution](https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/running_controllers_asynchronously.html)
  can reuse a previous result when a computation is still running.
  [Controller fallback](https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/userdoc.html)
  also depends on available interfaces. Holding the previous output
  would change Ricci's prescribed damping. The [earlier outage study](../../docs/experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
  motivates testing access to the fresh input while holding the command
  law fixed. No ROS or bus benchmark follows.
* [Wu et al.](https://arxiv.org/abs/2609.39822v2) separate model
  inference and robot-side latency in a different policy class.
  [DEFLECT](https://arxiv.org/abs/2605.19294v3) addresses actions
  that can become stale during asynchronous inference. Ricci has one
  guarded command per interval. A different policy would confound
  measurement of the current receiver.
* [ROS 2 tracing](https://arxiv.org/abs/2201.00393v4) measures
  instrumentation cost in its own runtime. The [Python clocks](https://docs.python.org/3.12/library/time.html)
  here distinguish elapsed time from CPU time. Socket transport,
  scheduling and tracing all consume budget. Use the first recorded
  timestamp past the edge to locate a delay. The timestamps alone do
  not establish what stalled a process.
