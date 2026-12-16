# Reconstruct the receiver schedule

The [plan](PLAN.md) covers 40 executions on three previously observed
G1 resets. The [index](evidence/measured/index.json) binds start records,
packets and cumulative phase receipts. Trial and job numbers begin at
zero. Run these commands at the repository root.

## Inspect without a simulator

```sh
uv sync --frozen
export PYTHONPATH="$PWD:$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
D=experiments/ricci_schedule
M=experiments.ricci_schedule
out="$(mktemp -d)"
.venv/bin/python -m "$M" --trial 17 --tick 489
.venv/bin/python -m "$M" --trial 17 --tick 490
.venv/bin/python -m "$M" --out "$out/score.json"
cmp "$out/score.json" "$D/evidence/assessment.json"
.venv/bin/python -m "$M.figure" "$out/timing.svg"
.venv/bin/python -m "$M.tables" "$out/measurements.md"
cmp "$out/timing.svg" "$D/timing.svg"
cmp "$out/measurements.md" "$D/MEASUREMENTS.md"
```

The [interval reader](reader.py) checks the selected packet, task,
worker handshake, command, sensor calendar and reconstruction witness.
The full check recomputes the score over every start. It also reads all
45 [N127 records](../ricci_receiver/README.md), checks their witnesses
and recounts the first crossings. Follow the [parent instructions](../ricci_receiver/REPRODUCE.md)
to repeat its full numerical controls separately.

* `host_origin_ns` is the scheduled release on the host. The interval
  clocks, candidate paths and `following` times are relative to it.
  `encoder_stamp` and `following.stamp` use simulated time in seconds.
  Release zero has no observation. The last selection has no next input.
* `raw` contains the original monotonic brackets, thread CPU ns and
  continuous ticks. Multiply ticks by the recorded numerator and divide
  by the denominator. Each mark records its job, name and argument.
  The argument may be a target, remaining time, sample index or the
  actual port timestamp. All lanes belong to the parent process. The
  child identities describe their startup threads. Worker computation
  and driver activity have their own receipts. The two unobserved
  variants leave the probe section absent.
* The sample for release `j+1` is drawn at substep eight of `j`.
  `captured` follows the sensor call. `queued` follows the simulator
  queue append. `delivered` follows retrieval. The existing event's
  `queued` instead marks handoff toward the source thread. `released`
  follows any hold on that thread. Both driver routes require this
  input. Using the simulator queue directly would bypass the contract.
* Edge sleep entries store the remaining time before requesting 75
  percent of it. `final_in` and `final_out` bracket the final wait
  function, which may find no time left. `edge_out` precedes return
  from the instrumented wait, `request` precedes lock acquisition and
  `acquired` follows it. A duration between probes includes work around
  the call. It cannot isolate time inside a kernel primitive.
* The [tables](MEASUREMENTS.md) use integer nanoseconds until display.
  For each sorted series of size n the rank is ceil(p × n). For fewer
  than 1,000 stamps p99.9 equals the maximum. Each `trials` entry
  contains burst starts, all empty jobs, issued refusals, veto reasons
  and the nearest-rank tails. `requalified_after_miss` runs from the
  first missed deadline to the next qualified publication. A terminal
  gap has no such duration. Resumption never erases a miss.
* `driver_round_trip` includes serialization and execution. Worker
  outbound time starts before the send and ends at controller entry.
  Inbound time runs from the reply send stamp to receipt. Feedback
  includes publication where applicable. CPU and elapsed time span
  measurement entry to return, including setup and drain. Compare
  [Mac resource accounting](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_resource.c)
  with the two retained usage snapshots. The maximum child RSS is a
  high-water statistic. Summing it with the parent peak cannot recover
  simultaneous residency. Phase wall time includes preflight, launches,
  postchecks, recording and exits. No device cost was measured.

## Recompute the plant and controller

Use the [locked environment](evidence/measured/plan.json) on the same
platform. Fetching the reference assets on a clean machine needs network
access. Keep the shell variables above.

```sh
N=experiments/ricci_numerics04/native
uv sync --project "$N" --frozen --python 3.12
P="$PWD/$N/.venv/bin/python"
"$P" -c 'from ricci_brain.model import fetch_reference; fetch_reference()'
"$P" -m pytest --import-mode=importlib -o addopts='' -q "$D" experiments/ricci_receiver
index="$(.venv/bin/python -c 'from experiments.ricci_schedule.pins import INDEX; print(INDEX)')"
nisayon run --label n128-repeat --timeout 1600 -- "$P" -m "$M.replay" \
  "$D/evidence/measured" "$index" "$out/replay.json"
.venv/bin/python -m "$M" --repeat "$out/replay.json"
```

Every trajectory starts from reset. The [native worker](../ricci_receiver/replay.py)
uses the measured dispatch opportunities, receipt dispositions and
selection edges. It recomputes observation draws, estimator and solver
history, commands, delayed inputs, contacts, drives, physics and terminal
checks. No measured future sensor vector is fed back. The verifier allows
different CPU and elapsed costs for the recomputation. Reproducing the
same host scheduling is outside this check.

## Collect a distinct development panel

Use the pinned Mac, AC power and a quiet measurement window. Stop other
builds, measurements and uploads. Preserve every start if interrupted.
Allow at least 1 GiB free. A new panel must use a new directory, plan
identity, receipts and output paths. Keep the archived pins intact.

```sh
new="$out/new"
"$P" -m "$M.record" "$new"
pin="$(shasum -a 256 "$new/plan.json" | cut -d' ' -f1)"
phase() {
  nisayon run --label "n128-phase-$1" --timeout 1600 -- "$P" -m "$M.record" \
    "$new" --phase "$1" --pin "$pin" > "$out/phase-$1-run.json"
}
phase 0
```

Check completion and review the observer evidence before phase 1.
Use `Study.open(folder, sha256_of_observer_json, phase=0)` and
`events.rows(study.load(i))`. Missing probes on the reference are
expected. Stop on a process or integrity failure.

```sh
set -eu
phase 1
phase 2
phase 3
sha="$(shasum -a 256 "$new/index.json" | cut -d' ' -f1)"
"$P" -m "$M.host" "$new" "$sha" "$out" "$out/power.json"
"$P" -m "$M.replay" "$new" "$sha" "$out/new-replay.json"
```

Keep output and receipts even when a gate closes. A changed platform
or implementation needs separate qualification. The [reader](archive.py)
checks the pinned assets and intervention sources.

## Alternatives and limits

[System Trace](https://developer.apple.com/videos/play/wwdc2016/411/)
can distinguish a thread waiting for a resource from a runnable thread
waiting for a CPU. This Mac had the command-line tools without the
System Trace recorder. The [Mach clocks](https://developer.apple.com/documentation/kernel/mach)
and [timebase](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/mach/mach_time.h)
give a check across system sleep. [CPython 3.12](https://docs.python.org/3.12/library/time.html#time.sleep)
permits a late wake. Neither a wall-time gap nor a small thread CPU
delta diagnoses why it occurred. [ROS 2 tracing](https://arxiv.org/abs/2201.00393v4)
motivates pricing the observer. Here the control is the same loop
without the probes. The [earlier local pacing comparison](../ricci_timing/PACE.md)
motivated retaining an absolute edge and testing one fewer sleep.

[Input age](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2020.20)
and [chain scheduling across cores](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2024.6)
give different tests for a proposed split. A dedicated closer might
record a decision earlier while the source remains behind the previous
integration. A design that also moves input release must specify who
owns the sample, validity and prior admission. It must price the new
handoff and compare the resulting live command. The [2026 survey of
real-time ROS 2](https://drops.dagstuhl.de/entities/document/10.4230/LITES.11.1.1)
reviews alternatives with different scheduling and transport assumptions.
These sockets provide no bounded execution guarantee.

[MuJoCo 3.3.2](https://mujoco.readthedocs.io/en/3.3.2/computation/index.html#reproducibility)
motivates retaining the version, architecture and numerical state.
[Earlier step-size reversals](../ricci_receiver/LOSSES.md) make it
important to keep exact failing schedules. The controlled simulations
say nothing about host throughput. None of the external performance
figures supplies a timing bound on this Mac.
