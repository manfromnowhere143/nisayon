# Reproduce N125

Use the project root. The [readback pins](pins.py) bind each index
and the separate after-the-fact analyses. The native environment is
the [existing lock](../ricci_numerics04/native/uv.lock). It includes
Python 3.12, NumPy 1.26.4, MuJoCo 3.3.2, OSQP 1.0.4 and PIQP 0.8.1.
The [measured plan](evidence/measured/plan.json) identifies the
acquisition platform, packages and source digests.

## Check records without simulation

```sh
uv sync --frozen
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
M=experiments.ricci_warning
.venv/bin/python -m "$M.report"
```

This reads the 24 compressed traces and every branch, reconstructs the
sensor alignment, checks the figure and re-evaluates the measured
records. It reports the saved native decision. Integrity checks alone
cannot establish that the simulator or sensors describe hardware.

## Regenerate the histories

```sh
N=experiments/ricci_numerics04/native
uv sync --project "$N" --frozen --python 3.12
P="$PWD/$N/.venv/bin/python"
"$P" -c 'from ricci_brain.model import fetch_reference; fetch_reference()'
"$P" -m pytest --import-mode=importlib -o addopts='' -q experiments/ricci_warning
"$P" -m "$M.replay"
```

Keep the [Unitree license](../ricci_brain01/UNITREE_G1_LICENSE.txt)
with the assets. Native replay checks exact histories with the original
numerical stack. Different platforms may disagree. Treat a mismatch
as a failed reproduction. It reconstructs all 24 controls, 141
interventions, 19 additional changed histories and ten closer looks
at the Seat grid. It repeats all nine measured services using their
recorded timing and dispatch decisions. The plant computes observations
from its own motion at every step. Replay does not remeasure latency.

## Enrollment and controls

The [trace declaration](TRACE.md) uses N124 blocks 2, 5 and 7
(seeds 4265574752, 3120305410 and 3720964434). Each has a 150 g tray
and sole friction coefficient 0.60. Cross four controllers with two
calendars on each reset. A uses OSQP with the existing fallback.
B continues OSQP on eligible rejection, C retries with PIQP and D
uses PIQP throughout. Every controlled computation starts. Validation
occurs at 20 ms except the single late job at 22 ms on delayed
branches. Preserve the numerical initialization after a lost reply.
There is no simulated acceleration of a measured job in the paced runs.

| Before executing | Source at declaration | Retained evidence |
| --- | --- | --- |
| [Three actions and request grid](WINDOWS.md) | `bde6373d49b3` | [141 assignments and file digests](evidence/windows/index.json) |
| [Rules, thresholds and selection](WARNINGS.md) | `698729c1671c` | [168 decisions](evidence/comparison/result.json) |
| [Paced order and stopping rule](DEV.md) | `09d7fe2ad351` | [Nine attempts](evidence/measured/index.json) |

The [trace index](evidence/trace/index.json) links the two timing
cases for each controller. A name such as `2D-1` means block 2,
controller D, delayed. The suffix `-0` denotes timely delivery.
[Branch execution](sweep.py) compares all earlier sensor, command,
drive and physics hashes, including the current input and the
already latched torque. [Rule comparison](compare.py) walks an
unchanged prefix only to the first request. An exact grid match
reuses that complete computed branch. Additional requests start from
reset. No method receives recorded future observations.

The [runtime](runtime.py) inserts the one-shot request between
estimation and the original solve. Only [delivered measurements](../ricci_brain01/ricci_brain/interfaces.py),
the estimated orientation, task phase, support and bank state, the
worker's preceding reply and the receiver fallback count reach
the rule. It never reads simulator pose, hidden contacts, true
friction, motor effort or a future label. Prescribed job numbers
in the action grid are offline probes. The public worker protocol,
controller source and terminal [task checks](../../src/nisayon/engine/contact_rules.py)
are unchanged. Complete service requires lift and step, setdown,
withdrawal and inspection through 800 intervals, with the original
limits. Three successive fallbacks still stop the run.

## Matching a wrench to a command

For each foot, let R rotate local ankle coordinates into the world
and o be that ankle's origin. For the four QP forces f at contact
sites p, [the trace](trace.py) records the sum of Rᵀf and the sum
of Rᵀ((p − o) × f). This uses the predicted pose at application.
The [sensor](../ricci_brain01/ricci_brain/sensing.py) reports the
noisy wrench about the corresponding moving origin in its local axes.
Its result includes the contact moment. This compares components
in the same body convention at two poses. It includes pose change,
controller tracking, contact dynamics and sensor noise.

For a qualified proposal at job j, require the receiver to issue
its exact torque and the [plant](../ricci_timing/plant.py) to latch
that command at j + 1. The response arrives at j + 2, sampled 4 ms
before delivery and 16 ms into the application period. A veto,
fallback, changed torque or invalid wrench excludes the comparison.
The [analysis](mechanism.py) found 17,790 aligned packets in 17,891
intervals. The 50-job summary uses 50 matches per history except
timely 7D, with 49. It takes separate Euclidean norms of the three
force and three moment differences before computing medians.

In each compressed original, `proposal` is the solver output,
`offered` the worker reply, and `selected` the receiver command.
`applied` is the digest of the preceding selected command or startup.
`drive` binds all ten simulated substeps and `last_effort` records
the final simulator actuator forces for diagnosis. The separate
`physical` rows support offline evaluation. The later [response
study](response.py) replays fixed grid rows for T and T + 1, plus
385 and 386 on timely 7D, checking each history before describing
the first different support decision. It changes no selection.

## Cost and retention

Available space was 391 MiB at entry. The [initial allowance](TRACE.md#resource-check)
was 314 MiB including integration copies and transient writes. The
trace plan recorded 2,135,937,024 free bytes at launch. The paced
plan recorded 72,803,479,552. The acquisition checked remaining
space between blocks or trials. All packets and interruptions were
retained. No storage cause for a timing failure was measured.

| Development work | Wall seconds | Recorded CPU seconds |
| --- | ---: | ---: |
| 24 original traces | 81.98 | 157.30 |
| 141 interventions | 221.45 | 831.94 |
| Seven rules, 19 extra branches | 95.42 | 255.14 |
| Nine paced attempts | 109.80 | 25.91 worker, 32.04 driver |

Controlled CPU sums timed subprocess work, including repeated control
calculations where required. Per-branch clocks can overlap. Wall time
includes the preparation inside each campaign. The original traces
occupy about 36 MiB and the nine attempts about 6.2 MiB. Subsequent
native readback of the nine attempts took 48.36 s and the ten load
reconstructions took 25.78 s. [Stage times](MEASUREMENTS.md) refer
only to the paced attempts.

[Runner timings](evidence/costs.json) also include verification. The
full verification command recorded 371.89 s on the runner clock and
3,391.70 s between UTC timestamps. The clock difference arose after
acquisition. Neither duration is a control latency. The paced command
recorded 110.50 s and 110.62 s respectively, including startup and exit.

A separate development acquisition uses a new directory. Keep its
index, start files, failures and packets. A different timing outcome
cannot replace any of the nine original observations.

```sh
out="$(mktemp -d)"
"$P" -m "$M.live" "$out/measured"
pin="$(shasum -a 256 "$out/measured/index.json" | cut -d' ' -f1)"
"$P" -m "$M.audit" "$out/measured" "$pin" "$out/review.json" --replay
```

## Why these comparisons?

[Camurri and colleagues](https://iit-dlslab.github.io/papers/camurri17ral.pdf)
estimate a probability of reliable contact using internal force sensing.
Ricci already tests load and kinematic consistency. I traced both
tests before considering a new estimator.
[Manuelli and Tedrake](https://groups.csail.mit.edu/robotics-center/public_papers/Manuelli16.pdf)
relate external joint torque residuals to candidate contacts.
Command history cannot furnish an independent measurement of motor
torque. I used the available foot wrenches.
[Orsolino and colleagues](https://arxiv.org/abs/1903.07999v3)
include joint torque limits in static support feasibility. The
relevant test here is dynamic completion with the coupled constraints.

[Kalyanakrishnan and Goswami](https://cdn.aaai.org/ojs/18815/18815-13-22538-1-10-20210930.pdf)
evaluate warning lead time and false positives. Here a warning only
earns credit if the changed command reaches the drive and preserves
service. [SafeFall](https://arxiv.org/abs/2511.18509) pairs a learned
predictor with protective control to reduce damage. The endpoint
here still requires the tray to be placed and inspected. These studies
motivate the controls. None supplies an external performance estimate
for this experiment.
