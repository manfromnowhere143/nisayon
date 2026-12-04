# Numerical quality before changing a controller

4 December 2026; literature cutoff 3 December 2026. This is exposed development
work, not fresh confirmation or a deployment decision. Preserve Brain 01, RB-02,
the two frozen phase producers, all original constraints and task thresholds.

Reconstruct all 68 retained phase-study policy prefixes with their exact producer
bytes, original solver environment, modeled timing and intervention assignments.
Verify every input manifest and compare every issued torque and disposition.
Recorded observations may reconstruct the original computation; they cannot
evaluate an alternative controller's physical future.

Capture the complete objective, constraint matrix, bounds, original row tolerances,
original solution/dual and original primal warm start at every 50th tick, ticks
295–305, the final three ticks and every rejected solver call. These rules precede
alternative results. Keep all selected problems, including ordinary successful
controls. Count missing calls and source/reproduction failures explicitly.

Compare OSQP 1.0.4 at original settings, a tighter convergence setting, current
OSQP 1.1.3, PIQP 0.8.1, ProxQP 0.8.4, DAQP 0.11.2 and Clarabel 0.11.1 where
their published interfaces support the exact problem. Versions were checked
against release dates and native arm64 wheels before installation. Preserve the
original environment. New packages belong to a separate locked research profile.

Use original variables, objective and constraints; exact equality rows must remain
equalities. Do not introduce slack, soften constraints or enlarge tolerances to
obtain a favorable result. Solver-native scaling is allowed and recorded. The
shared audit evaluates original-unit row residuals, objective, dual stationarity,
dual signs and complementarity. Numerical KKT diagnostics are not formal interval
certificates, physical-feasibility proofs or hardware real-time qualification.

Report native status separately from checked feasibility. Comparison settings
target absolute/relative convergence of 1e-9 where supported, with bounded
iterations; actual achieved quality determines comparability. Include conversion,
setup and solve latency, and preserve cold starts and original-primal warm starts
as different conditions. Do not rank a solver by timing alone. All methods see
the same selected problems; a solver failure remains in its denominator.

Before alternative results, define the shared diagnostic pass: maximum original
row violation divided by its original tolerance at most 1; stationarity infinity
norm divided by max(1, |Px|_inf, |q|_inf, |A^T y|_inf) at most 1e-7; absolute
complementarity sum divided by max(1, |objective|) at most 1e-7; impossible dual
sign magnitude at most 1e-9. Retain the unscaled diagnostics too. This is a
floating-point screening rule, not a bound on distance to the exact optimizer.
Require a solver success status separately. Compare objectives only among these
screened points. Record three repetitions per problem, rotate method order with
seed 147, and count every repetition failure. Timing excludes input reading and
the independent audit but includes Python conversion, construction and solving.
Warm up bindings on a constructed control before timing. Persistent workspace
reuse, energy, thermal isolation and hard worst-case bounds remain unmeasured.

ProxQP infeasibility-test thresholds are also set to 1e-9, because the November
2026 benchmark reports a false positive at its looser default on another problem
family. This is an explicit tested configuration, not a claim about every default.

The first pass selects numerical candidates only. Any action-changing experiment
must start again from reset and recompute its own observations and state. Clock
and solver interventions remain separate. A numerical improvement cannot promote
the rejected clock candidate or establish a benefit from diagnostic action choice.

The immediate physical mission still requires calibrated measurement and a valid
pad-change pilot. No remote compute, physical robot operation or new learned
controller is introduced by this numerical study.
