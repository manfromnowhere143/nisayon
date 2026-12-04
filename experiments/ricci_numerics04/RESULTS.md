# Better numerical solutions, rejected controller changes

4 December 2026; literature cutoff 3 December. The result separates numerical
accuracy from physical task performance. Dense PIQP is the only tested
configuration to pass the declared shared numerical screen on every captured
problem instance. Its full controller substitution fails the native
non-regression rule under both clock implementations.

## Numerical comparison

Both original phase-study producers were reconstructed in their original
environment. All **34,916 commands across 68 episodes** matched exactly.
Fixed selection rules retained **1,692 QP instances**: 843 legacy and 849 sampled
phase. The selection includes every rejected solver output, regular successful
controls, landing-boundary samples and terminal samples. Two earlier braking-
envelope refusals occur before a QP exists; they remain explicit in the
[instance accounting](../../docs/experiments/results/ricci-numerics04-2026-12-04/instance-accounting.json).
There are 871 distinct objective/constraint/tolerance array sets. Shared prefixes
mean these are not independent statistical trials.

Eight configurations produced **40,608 solver trials**, three repetitions of each
instance/configuration. Every retained solution was read back and its diagnostics
recomputed, with complete assignment and repetition checks. All 5,076 original
OSQP trials reproduce the captured primal and dual arrays bit for bit.

The common screen checks original-unit constraint tolerances, stationarity,
complementarity and dual signs, separately from native solver status. It is
stricter than the existing controller's feasibility gate; a failed screen does
not itself establish physical danger. Numerical diagnostics are not formal
interval certificates or proofs of physical feasibility.

| Configuration | Instances passing every repetition | Originally rejected solves passing every repetition | Median total ms | p99 total ms |
|---|---:|---:|---:|---:|
| OSQP 1.0.4, original settings | 342/1,692 | 0/203 | 1.391 | 8.153 |
| OSQP 1.0.4, tighter settings | 1,687/1,692 | 200/203 | 5.658 | 74.304 |
| OSQP 1.1.3, original settings | 342/1,692 | 0/203 | 1.387 | 8.049 |
| OSQP 1.1.3, tighter settings | 1,687/1,692 | 200/203 | 5.625 | 73.593 |
| PIQP 0.8.1, dense | 1,692/1,692 | 203/203 | 0.892 | 1.714 |
| ProxQP 0.8.4, dense | 1,674/1,692 | 200/203 | 0.387 | 1.545 |
| DAQP 0.11.2, dense | 1,618/1,692 | 187/203 | 0.115 | 0.237 |
| Clarabel 0.11.1, sparse conic | 1,689/1,692 | 203/203 | 2.790 | 3.441 |

Timings include conversion, construction and solving on an Apple M1 Pro with
16 GiB RAM. Input reading and independent checking are excluded. Three trials
are a small latency sample; no CPU isolation, thermal characterization, energy
measurement or hardware worst-case bound is established. OSQP and DAQP receive
the original primal warm start; the other bindings initialize natively. No method
reuses a persistent solver object. Configuration details are in
[solvers.py](solvers.py) and the prospective [contract](CONTRACT.md).

Among screened solutions, PIQP's maximum relative objective difference from the
lowest screened objective was 3.51e-8. This cross-check is not an exact optimality
bound. The original captured controller accepted 1,489 instances; 1,496 original
points satisfy the separate row-feasibility check. A feasible point, a converged
optimizer and an admitted command are different results.

## Native comparison

The controller adapter reproduced all 1,692 audited PIQP solutions exactly.
Python and all inspected NumPy, SciPy, MuJoCo and original OSQP package bytes
match the original environment. The new frozen producers change the numerical
backend and declare its dependency; objectives, constraints, sensors, physical
configurations, task evaluator and modeled delivery timing remain unchanged.

Each of the 68 new episodes starts from reset and generates its own later states
and observations. The two original cells are retained runs, reverified and
rescored. All **136 episode manifests and outcomes** pass the native audit.

| Clock / solver | Completed | Nominal completed | Censored | Rejected solver outputs |
|---|---:|---:|---:|---:|
| Legacy / original OSQP | 14/34 | 8/8 | 3 | 113 |
| Legacy / PIQP | 15/34 | 5/8 | 0 | 7 |
| Sampled phase / original OSQP | 19/34 | 7/8 | 5 | 90 |
| Sampled phase / PIQP | 13/34 | 6/8 | 0 | 0 |

Legacy-clock PIQP gains eight completions but loses seven, including nominal
cases 00, 03 and 05. Sampled-clock PIQP gains three but loses nine, including
nominal cases 03 and 06. **Both substitutions fail the declared non-regression
rule.** Removing numerical rejections did not establish task repair. The legacy
PIQP arm also reports seven new primal-infeasibility statuses; these are solver
reports, not independently certified infeasibility results.

The sampled-clock audit checks all 16,735 new phase updates, alongside the
18,267 original updates. The two new campaigns take 388.993 seconds of measured
runner wall time and retain 3,511,011,331 bytes. One new host policy deadline miss
is recorded in the legacy arm and none in the sampled-clock arm. Fixed modeled
delivery time remains separate from these host measurements.

The intervention starts during controller initialization. It is not an isolated
repair at the old terminal failure, and the new trajectories do not prove what
would happen if only that terminal decision changed. Nor do they identify a
pure rounding effect, a benefit from diagnostic action choice, or the cause of
the observed regressions.

## Decision and remaining work

Retain PIQP as a numerically qualified research candidate on this captured corpus;
do not replace the original controller. Keep both failed native substitutions and
their raw trajectories. The evidence supports a sharper next experiment:
selective solver escalation after the original admission checks reject an output,
while requiring the entire preceding command/observation prefix to match. Every
changed action must generate new downstream physics. This is a proposed next
intervention, not an established correction.

Controller objective adequacy, force allocation, contact margins and closed-loop
sensitivity remain hypotheses to investigate. Offline coverage does not transfer
automatically to the new states induced by another solver. Fresh confirmation,
physical calibration, hardware deadlines and independent owner value remain open.
Predictive control must wait for the current numerical/control and nominal gates.

One initial capture was excluded because source formatting occurred during its
execution; both captures were repeated with entry-time source copies and change
detection. The native protocols also retain the original assignment template's
creation timestamp. A [metadata correction note](../../docs/experiments/results/ricci-numerics04-2026-12-04/native-metadata-note.json)
separates that date from the new execution; the original bytes remain unchanged.
The first native audit's refusal label included two pre-solver braking refusals;
the final audit reports those separately. These corrections alter no physical run.

The [evidence packet](../../docs/experiments/results/ricci-numerics04-2026-12-04/README.md)
and [reproduction instructions](REPRODUCE.md) distinguish public numeric data,
retained local native stores, raw trial records and compact reports.
