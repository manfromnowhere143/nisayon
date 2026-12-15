# Check N126 from the source checkout

Use the repository root. [The reader](reader.py) imports the original
study validators. Keep the repository paths intact. This experiment
adds no installed CLI or hardware endpoint.

## Read the retained evidence without a simulator

```sh
uv sync --frozen
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
M=experiments.ricci_service
D=experiments/ricci_service
out="$(mktemp -d)"
.venv/bin/python -m "$M" N126 0 --tick 325 --sensors attested
.venv/bin/python -m "$M" N125 6 --compare 8
.venv/bin/python -m "$M" N122 8 --tick 557 --sensors attested
.venv/bin/python -m "$M.verify" > "$out/check.json"
cmp "$out/check.json" "$D/evidence/verification.json"
.venv/bin/python -m "$M.figure" "$out/receiver.svg"
cmp "$out/receiver.svg" "$D/receiver.svg"
```

Trial and tick numbers start at zero. Use `--all` to print every
interval. The figure numbers runs from one. Trial 00 is the first
run. [The pins](pins.py) identify the measured index, replay and
controlled panels. [The older index pins](records.py) live with
their original studies. The reader checks design, packet coverage,
message identities, timestamps, job disposition, applied decisions
and trace evaluation. A matching record cannot establish physical truth.

## Recompute from reset

The native bindings are specific to the [recorded platform](evidence/measured/plan.json).
The measured Mac used macOS 14.4 arm64, Python 3.12.13, MuJoCo 3.3.2,
NumPy 1.26.4, SciPy 1.13.1, OSQP 1.0.4 and PIQP 0.8.1. Exact replay
can fail on a different machine. Retain that disagreement. Use the
same shell and a fresh output directory. The reference fetch needs
network access if the model has not already been staged.

```sh
N=experiments/ricci_numerics04/native
uv sync --project "$N" --frozen --python 3.12
P="$PWD/$N/.venv/bin/python"
"$P" -c 'from ricci_brain.model import fetch_reference; fetch_reference()'
"$P" -m pytest --import-mode=importlib -o addopts='' -q "$D" \
  experiments/ricci_warning experiments/ricci_recovery experiments/ricci_deadline \
  experiments/ricci_state experiments/ricci_boundary experiments/ricci_timing \
  experiments/ricci_research
"$P" -m "$M" N125 7 --sensors replay --tick 36
"$P" -m "$M.encoder" > "$out/encoder.json"
"$P" -m "$M.replay" "$out/replay.json"
"$P" -m "$M.measured" "$out/measured_replay.json"
"$P" -m "$M.screen" "$out/screen"
"$P" -m "$M.resolution" "$out/resolution"
.venv/bin/python -m "$M.verify" --repeat "$out" > "$out/repeated.json"
cmp "$out/repeated.json" "$D/evidence/verification.json"
```

The [second check](verify.py) requires the same replay source digests,
trial identities, expanded sample hashes, terminal results, intervention
assignments and byte-identical controlled group records. Each native
replay checks the full saved path internally. Free space, elapsed time
and CPU cost can differ. Preparation and simulation cost for one pass
on the study host follows. Each batch used up to three subprocesses.
CPU sums the measured task regions across workers.

| Offline calculation | Services | Intervals | Wall seconds | CPU seconds |
|---|---:|---:|---:|---:|
| [N122, N124, N125](evidence/replay.json) | 91 | 60,041 | 184.36 | 542.54 |
| [N126](evidence/measured_replay.json) | 8 | 6,400 | 22.08 | 57.51 |
| [Contact and delivery](evidence/screen/index.json) | 72 | 51,943 | 156.81 | 456.71 |
| [Selected interruption](evidence/resolution/index.json) | 20 | 15,102 | 83.44 | 161.53 |

A [second run](evidence/repeat.json) matched all 99 replay rows and
all 24 controlled group files, covering 72 scheduled and 20 further
services. The second execution of the same programs took 448.99 s
across the four batches. Both passes used the same host and disclosed
conditions. The receipt records the compared fields, their shared
digest and the two complete file hashes. The latter differ because
each pass measures its own costs. The native tests above passed 304
checks across eight Ricci experiment directories.

The controlled solver clock is fixed at release. Its zero-valued marks
describe this convention. They are unsuitable for estimating runtime.
The [screen](SCREEN.md) uses the N125 controlled calendar and checks
the original-resolution references and intervention hashes. The
[follow-up](FOLLOWUP.md) selected one exposed condition. Changing the
integrator changes the discrete contact dynamics. Both keep the same
contact model, control period, sensor sampling and evaluator. Counting
intervals, branches or repeated resolutions as independent trials
would overstate the information.

## Acquire a separate timing sample

Use the [frozen protocol](PLAN.md) and [native lock](../ricci_numerics04/native/uv.lock).
Run only on the declared host profile, without concurrent tests,
replays or intentionally competing tasks. This produces new observations.
The published runs retain their original digests. The acquisition
records the design, start, host samples, compressed job history and
completion separately. Keep all partial attempts. A failed preflight
or an interrupted acquisition does not authorize replacing a trial.

```sh
set -e
fresh="$(mktemp -d)/measured"
"$P" -m "$M.acquire" "$fresh"
pin="$("$P" -c 'from hashlib import sha256; import sys; print(sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$fresh/plan.json")"
for session in 0 1 2 3
do
  "$P" -m "$M.acquire" "$fresh" --session "$session" --plan-sha "$pin" > "$fresh/$session.log"
  cat "$fresh/$session.log"
done
index="$(tail -n 1 "$fresh/3.log")"
for trial in 0 1 2 3 4 5 6 7
do
  "$P" -m "$M" N126 "$trial" --acquisition "$fresh" "$index" --sensors replay
done
```

Record the final index digest separately at acquisition. That value
binds the completed group. A digest taken later from a different copy
cannot authenticate the group. The local reader checks the enrollment
and the requested trial. Checking all eight trials requires all eight
reads. An interrupted service can end before job 325. Check its
actual length before selecting an interval.

The [original plan](evidence/measured/plan.json) reserved 192 MiB
with 67.9 GiB free. The screening and follow-up plans required 96
and 64 MiB respectively. The retained N126 evidence occupies about
8.6 MiB. There is no evidence here attributing a missed command to
disk space.

## What the comparisons borrow

* The [ECRTS study of data age and reaction time](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2023.10)
  motivates following propagation through a chain. Here, host validation
  and the simulated effect have separate clocks. The paper's worst-case
  bounds do not transfer to these measurements. Python's [time API](https://docs.python.org/3.12/library/time.html)
  distinguishes monotonic wall time from thread CPU.
* [Asynchronous ros2_control](https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/running_controllers_asynchronously.html)
  can reuse the preceding result. [Fallback activation](https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/userdoc.html)
  depends on available state and command interfaces. Ricci's velocity
  term requires a current encoder. An [earlier Nisayon outage](../../docs/experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
  kept its input driver running. A late driver raises a separate question.
* [RESCUE](https://arxiv.org/abs/2610.13516v1) evaluates the value of
  acting on a warning. [Hold Before You Step](https://arxiv.org/abs/2611.38538v1)
  studies information and delay with a fixed recovery policy on a
  simulated G1. Here the candidate can fire while its landing target
  remains unavailable. Both the request and first effective job matter.
* [SimuGuard](https://arxiv.org/abs/2610.41857v2) investigates contact
  artifacts on other tasks. [MuJoCo's reproducibility notes](https://mujoco.readthedocs.io/en/3.3.2/computation/index.html#reproducibility)
  explain why exact replay depends on numerical state and version.
  Repeating a fixed simulation and refining its step ask different
  questions. [OSQP's stopping rule](https://osqp.org/docs/solver/index.html)
  and [N124's numerical analysis](../ricci_recovery/NUMERICS.md)
  explain why Ricci still checks every row in original units.

These are design comparisons. The external studies have not been
replicated on the tray task.
