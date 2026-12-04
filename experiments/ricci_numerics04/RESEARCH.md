# Select a numerical method for the problem Ricci actually solves

Assessed 4 December 2026; public literature cutoff 3 December. Ricci's retained
controller solves a 59-variable convex quadratic program with 104–116 rows. The
decision is whether a different optimizer can satisfy its original numerical
obligations and improve the resulting task. Neither a solver's status nor a
feasible LP witness answers both questions.

The [source ledger](../../docs/experiments/results/ricci-numerics04-2026-12-04/research-sources.json)
records versions, dates and inspection depth. The implementation review covers
interfaces, termination and selected conversion/infeasibility paths. It is not a
proof audit of every solver, and the published benchmark suites were not rerun.

| Alternative | Evidence and maturity | Decision for this experiment |
|---|---|---|
| OSQP 1.0.4 and 1.1.3 | Official [termination rules](https://osqp.org/docs/solver/) depend on absolute and scaled relative residuals. Original 1.0.4 behavior is retained; 1.1.3 was released 12 June 2026. | Test original and tighter settings on the same QPs. Preserve the original environment. |
| PIQP 0.8.1 | [Original paper, v2, 15 September 2023](https://arxiv.org/abs/2304.00290v2); proximal interior-point method, current native dense/sparse bindings. [Source](https://github.com/PREDICT-EPFL/piqp/tree/v0.8.1) and dual/gap termination inspected; release 30 November 2026. | Test dense native binding. Selected for the conditional native experiment because it alone passes every local problem under the declared screen. |
| ProxQP 0.8.4 | [TRO 2025 paper and implementation](https://simple-robotics.github.io/publications/proxqp/); proximal augmented Lagrangian method with warm-start support. Release 28 November 2026. | Test dense binding with gap checks and explicitly tighter infeasibility thresholds. Do not infer that its default configuration was tested. |
| DAQP 0.11.2 | [Official implementation](https://github.com/darnstrom/daqp/tree/v0.11.2); dual active-set method, Python primal warm-start path inspected. Release 10 November 2026. | Test its original-primal warm start, native equality representation and signed row duals. Low latency does not excuse a failed common quality check. |
| Clarabel 0.11.1 | [Official quadratic/conic interface](https://clarabel.org/stable/python/getting_started_py/); sparse Rust solver with Python binding. Release 11 June 2025. | Independent conic formulation of the exact same quadratic objective and linear constraints; verify row/dual reconstruction on known optima. |
| ODYN v2, 7 April 2026 | [Original paper](https://arxiv.org/abs/2602.16005v2) reports an all-shifted non-interior proximal method. Its abstract describes an open implementation, but the paper's availability footnote defers code until acceptance. | No official runnable implementation established by this investigation. Do not install the unrelated PyPI package with the same name. Keep a replaceable solver interface. |
| cuPIQP v1, 29 October 2026 | [Original paper](https://arxiv.org/abs/2610.41021v1) targets batched GPU QPs. [Installation](https://predict-epfl.github.io/cupiqp/installation/) requires Linux and NVIDIA CUDA; no CPU fallback. | Not executable on this M1 Pro. A batch-throughput result does not rank a single sequential controller QP. |
| Warm-IP v1, 9 October 2026 | [Original paper](https://arxiv.org/abs/2610.13805v1) combines path-following ADMM and interior-point refinement. [Source](https://github.com/Radiotherapy-Optimization/Warm-IP) uses MKL PARDISO and reports its strongest results on large problems. | No native arm64 execution established. Replacing its linear-algebra backend would create another research implementation requiring its own qualification. |

The November 2026 [legged-robot benchmark](https://arxiv.org/abs/2510.21773v3)
separates setup reuse from warm starting, compares achieved accuracy, and reports
a false default infeasibility decision on a different ProxQP problem family.
Its released ancillary files make those claims inspectable. Its C++ WBC timings,
two-posture robot coverage and partly incomplete historical version pins do not
establish a ranking for this Python controller. We use its experimental lessons,
then measure the actual interface and problem family here.

The comparison does not exhaust qpmad, eiquadprog, qpOASES, HPIPM, generated code,
custom KKT factorizations or persistent allocation. Those remain credible options
for a different integration/performance study. This result selects among eight
tested configurations; it does not establish the world's best QP solver. Native
workspace reuse, warm-start policies, energy, sustained load and hardware deadlines
remain unqualified. No dependency wins because it is newer or more widely used.

## Keep numerical and control claims separate

The common check recomputes original-unit feasibility, the original objective,
stationarity, dual signs and complementarity using separate scalar accumulation.
Its thresholds are declared in the [contract](CONTRACT.md). They are useful
floating-point diagnostics, not interval proofs or exact distance-to-optimum
bounds. Cross-solver objective agreement supplies another check; it cannot
establish that the controller objective captures the physical task adequately.

The original formulation remains unchanged, including its regularization and
hard constraints. Tightening an optimizer may select a different force/acceleration
allocation even when both solutions satisfy those constraints. If that changes
torque, all later physical states and observations must be generated again. The
[native contract](NATIVE_CONTRACT.md) tests this consequence separately for both
clock variants and preserves every regression.
