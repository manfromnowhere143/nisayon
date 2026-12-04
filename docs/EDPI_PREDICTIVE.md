# Predictive evidence must survive execution

**3 December 2026 · gated EDPI extension.** A forecast can rank an action
correctly while the controller delivers a different action, misses its deadline,
or rejects its numerical solution. Nisayon should qualify the complete path from
prediction to measured consequence. The immediate implementation is an offline
finite-scenario analysis in the existing engine and a separate native experiment
on Ricci's outstanding landing-transition gate.

The [research review](../work/research/edpi-predictive-2026-12-03/RESEARCH.md)
compares current primary literature and inspected implementations. Predictive
sufficiency, action contrasts and counterfactual auditing already have substantial
prior art. This extension establishes neither novelty nor competitive superiority.

## Implemented boundary

`nisayon.engine.predictive.assess_predictive_sufficiency` takes losses for the
same finite action set in each supplied joint scenario, explicit admissibility
statuses, a regret tolerance and an absolute loss ceiling. It returns all tied
minimum-regret candidates that meet both limits, exact rational bounds and
worst-case witnesses. Empty or malformed models raise an error. Missing coverage,
task confirmation and physical authorization remain explicitly unestablished.

Let $H$ be a nonempty supplied scenario set. For each scenario, $A_h^+$
contains actions declared admissible or whose admissibility is unknown. A
candidate must belong to $A_{\cap}$, the intersection of actions explicitly
declared admissible in every scenario. For $a\in A_{\cap}$, compute

$$
U_R(a)=\max_{h\in H}\max_{b\in A_h^+}
       [\ell(h,a)-\ell(h,b)],\qquad
U_L(a)=\max_{h\in H}\ell(h,a).
$$

The same scenario supplies both losses in each contrast. Independently taking
the largest candidate loss and smallest comparator loss across different
scenarios can invent a physically impossible pair. Unknown comparators remain
in the inner maximum; removing them could understate regret. An unknown action
cannot be selected. The admissibility declaration must include constraints and
timing, and still needs external verification.

If the actual joint loss vector is a supplied scenario, every selected action
is truly admissible, and each scenario's possible-comparator set contains its
actual feasible alternatives, actual regret is at most $U_R$ and loss at most
$U_L$. This follows directly because the actual contrast is included in the
maxima. The implementation checks the arithmetic, **not those premises**.
These are finite identification bounds, not confidence intervals. No prior
distribution, causal identification, interpolation between scenarios or
continuous-action coverage is inferred.

This extends the existing finite identification module's declared-hypothesis
discipline from observation consistency and decision-label agreement to loss
contrasts. The existing identification and experiment-selection functions retain
their current semantics. A caller must justify how surviving hypotheses become
joint loss scenarios; this module does not automatically perform that transfer.

For example, scenario losses `(0, 1)` and `(999, 1000)` give the first action
zero regret but worst absolute loss 999. It is inadmissible under an absolute
loss ceiling of 998. Conversely, `(0, 0.001)` and `(0.001, 0)` leave both actions
unresolved at zero regret tolerance. A small prediction error can change a
decision; a large shared error can leave its ranking unchanged.

The familiar uniform-error result $R(\hat a)\leq2\epsilon$ remains a useful
coarse baseline under the same admissible action set. The implemented routine
uses the supplied joint losses directly and preserves their shared uncertainty.
It introduces no new dependency and makes no learned-model claim. Tests compare
729 complete small games against explicit hindsight optima and exercise missing
admissibility, absolute-loss rejection, ties, malformed evidence and arithmetic
overflow. Local timing is retained separately from real-time qualification.

## Interfaces for stronger predictors

The implemented function accepts finite loss/admissibility mappings. The richer
provider contract below is a **proposed adapter boundary**, not a shipped schema
or permission to operate hardware. Use the existing qualification SDK for source
binding, applicability, execution records and mandatory confirmation.

| Boundary | Required meaning |
| --- | --- |
| Decision context | Same permitted observation history, acquisition/delivery clock intervals, calibration identity, physical configuration and reset scope. |
| Candidate | Action units/frame, sequence and horizon, controller/translator identity, scheduled delivery, admissibility conditions and task loss definition. |
| Prediction | Joint scenario identity across alternatives; model/version, uncertainty construction, support assumptions, invalid/unknown outputs and full inference cost. |
| Execution | Separately retain proposed, admitted, issued and applied commands, timestamps, saturation, fallback and termination. A selected action label is insufficient. |
| Counterfactual comparison | Recompute all downstream state and observations after an intervention. Exact simulator branching requires controller, estimator, queue, solver warm-start and RNG state as well as plant state. Until that is qualified, run from reset. |
| Qualification | Independent measurements where available, explicit coverage and censoring, frozen limits, applicability after change and fresh task confirmation. |

A predictor may be mechanistic, learned, hybrid or an external model. Replacing
it must not change the measurement or acceptance rule. Calibration samples and
untouched confirmation conditions cannot become model-selection data. A
claim about joint counterfactual outcomes or per-instance regret requires a
justified coupling; separate marginal predictions do not identify it. Statistical
coverage also requires a valid calibration design. A low regret bound cannot
establish that every available action is physically acceptable.

## Native result before predictive control

The [phase experiment](../experiments/ricci_phase03/RESULTS.md) executed 68 new
MuJoCo episodes on the pinned Apple Silicon environment: 34 legacy and 34
candidate runs, each from reset. All 34 legacy trajectories exactly reproduce
the retained RB-02 trajectories. The candidate satisfies 18,267 audited sampled
clock updates, but loses three previously observed completions. It is **not
promoted**. QP admission and fresh confirmation remain open.

This is relevant to EDPI's Learn–Act–Transform distinction. Changing clock and
landing semantics changed outcomes without learning a better world model. It
also introduced regressions. An architectural intervention therefore needs the
same outcome and regression discipline as a learned prediction. The experiment
does not establish a general advantage for changing embodiment or control.

## Next executable work

The [numerical follow-up](../experiments/ricci_numerics04/RESULTS.md) reconstructs
1,692 QP instances and compares eight configurations. PIQP passes every captured
instance, but 68 new native runs reject both full controller substitutions after
nominal and task regressions. Investigate selective escalation after the original
controller refuses an output, requiring exact earlier-prefix agreement and new
downstream physics. A better optimizer cannot qualify its controller objective.
Any subsequent clock candidate must explicitly account for the observed tiny
pre-landing interpolation differences, beginning at tick 100 in nominal cases.

After a source candidate clears numerical and nominal-regression gates, freeze
development/calibration/confirmation splits and compare a competent reactive
controller, mechanistic MPC, a lightweight learned predictor and an evidence-
directed mechanism on matched native closed-loop tasks. Include a privileged
model control, matched budgets and failure cases. Vary friction, mass/inertia,
force, observation delay and horizon only within a declared domain. Report
harmful choices, missed beneficial choices, abstentions, constraint violations,
censoring and full costs. The present 68 runs are exposed development evidence.

The next physical study follows the [measurement-first pilot](engineering/BRAUDE_PILOT.md).
Offline and simulated results do not substitute for calibrated physical measurements
or establish an independently owned consequential decision.
