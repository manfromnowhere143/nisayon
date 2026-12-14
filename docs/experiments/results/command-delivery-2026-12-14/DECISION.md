# Which correction can reach the next command slot?

14 December 2026 · Prospective decision after the exposed preflight.
I reproduced [the G1 stop](../contact-transition-2026-12-14/README.md#why-the-supervisor-stopped)
at tick 333 on the changed soles with 220 g. The original simulator took
3.44 s here. Three consecutive refusals ended the run with the tray attached.
My earlier strict solve restored the two censored tasks on a fixed clock.
The measured calls exceeded 20 ms. A smaller iteration budget failed convergence.
Neither result authorizes more time or a looser row tolerance.

## What I will change

I will keep the original controller, sensor path, initialization, task,
supervisor, torque, dynamics and original-unit row checks. I will compare
four numerical policies after startup on the same 59-variable problem.

* **Original** runs the existing OSQP 1.0.4 controller.
* **Dense** uses the existing PIQP 0.8.1 bridge on every new control solve.
* **Immediate** calls that bridge only on a finite OSQP solution with
  status 1 or 2 whose original normalized row violation exceeds 1.
* **Last** uses the same condition only after two consecutive supervisor
  refusals. This is the last opportunity to avoid an unqualified exit.
  It cannot repair an earlier violation.

No arm may select a command using true state, seed, future observation,
task score or the other arm's answer. Selective arms get one extra solve
of the same matrices per eligible tick. PIQP initializes cold. Its result
passes through the existing controller and supervisor. Record both points,
bounds and rows at each retry. Before the first intervention require identical
plant, sensor and applied command prefixes, including the interval already
in progress. Regenerate the suffix by integrating the changed system.

## Why these alternatives

I read the [PIQP algorithm description](https://arxiv.org/abs/2304.00290)
and [OSQP stopping rules](https://osqp.org/docs/solver/index.html). The former
combines an interior point method with proximal regularization. OSQP's
relative terms and the controller's fixed row limits answer different
questions. [Dinh's comparative review](https://arxiv.org/abs/2510.21773)
discusses active-set methods for whole-body control. The [CuPIQP abstract](https://arxiv.org/abs/2610.41021)
addresses batched GPU workloads. Neither abstract decides the latency of
a single released job on this CPU. I used the [existing eight-way comparison](../../../../experiments/ricci_numerics04/RESULTS.md)
and inspected its [bridge](../../../../experiments/ricci_numerics04/numerical_solver.py).
The faster DAQP and ProxQP configurations missed some prior numerical
checks. PIQP passed all 1,692, yet the old full replacements lost seven
and nine completed tasks. Those losses motivate preserving the trajectory
up to a specific refusal. This study implements the selective comparison
proposed there. It does not claim a new solver.

## Delivery contract

One tick lasts 20,000,000 ns. Job k uses the latest delivered observation
and predicts to the next edge. During its computation the previous
command advances the plant by ten 2 ms steps. A result exactly on the
edge is in time. Test the historical fixed delay separately from elapsed
policy time measured on this Apple M1 Pro development host. Time from
entry to completion of the guarded policy call, including fallback solve
and command construction. No actuator transport time or OS scheduling
guarantee is assumed. Recording and offline simulation are outside that
time. The host measurement drives a simulated clock, without wall pacing.

I separate missed releases from late commands following the distinction in
[the ECRTS analysis, section on handling misses](https://drops.dagstuhl.de/storage/00lipics/lipics-vol165-ecrts2020/LIPIcs.ECRTS.2020.21/LIPIcs.ECRTS.2020.21.pdf#page=7).
My combination has its own rules. A single nonpreemptive worker skips
releases while occupied. A late output is discarded even after the job
finishes. Internal estimation and solver memory persist until the worker
can run again. An independently available supervisor at each edge uses
the last admitted torque and the observation at that release for bounded
continuation. A discarded output cannot update that torque or release a
fixture. After three consecutive refusals the run ends. This assumes
the local supervisor and its inputs remain available. No stability,
outage recovery or safe-stop guarantee follows.

## Fixed comparison and rejection conditions

I use the eight exposed cases from the previous [retry panel](../../../../examples/qualification/contact_transition/design.py).
There are two 70 mm recipes and four resets. Run every arm on both
clocks, one complete block at a time, rotating arm order. Charge starts,
all computation, refusals, skipped releases and stops. The fixed comparison
isolates numerical effects. The timed comparison asks what one measured
execution delivered. Host jitter may change that path. Require the fixed
original to reproduce the historical traces. I will also force late
delivery on the two last-chance retries, and miss a release on an otherwise
ordinary trajectory. These are constructed scheduler tests.

To advance a method it must preserve six completed tasks and complete both
previously censored tasks, parking and inspection on both clocks. A
measured overrun or skipped release blocks clean timing qualification.
Require equality with the original up to the first selective retry on
the fixed clock. If several methods qualify, choose the fewest extra
or substituted solves across both clocks, then last, immediate, dense.
Equal or better conventional results refute a selective advantage.
There is no presumption that PIQP is necessary or that either choice wins.

For an eligible method reserve four new reset blocks at 160, 190, 210
and 240 g before collecting any terminal result. Generate seeds after
freezing the implementation. Test original 60 mm parent, original method
on each proposed 70 mm recipe and the chosen method on each, all under
measured delivery. Protect every control completion. Require task,
parking, inspection and at least 5 mm more sustained lift over the
original parent per pair. Report every overrun. An unqualified reference
leaves that comparison unresolved. Without an eligible method keep the
confirmation set unopened. This is a finite simulation study. The two
old failures remain exposed. No sampling, hardware or deployment claim.
