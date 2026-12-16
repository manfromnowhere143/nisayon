# Experiments

[Ricci receiver scheduling](../../experiments/ricci_schedule/README.md)
compares two waits and follows the next sample into the next command.
The [40 starts](../../experiments/ricci_schedule/MEASUREMENTS.md)
include a missed challenge and stops with command coverage.

[Ricci receiver timing](../../experiments/ricci_receiver/README.md)
compares 45 measured simulations. Giving the receiver the current
encoder sample directly covered three imposed driver delays. Separate
stops during ordinary operation and worker delays kept the controller
unchanged. [Inspect one release or reconstruct the study](../../experiments/ricci_receiver/REPRODUCE.md).

[Ricci service deadlines](../../experiments/ricci_service/README.md)
separate a timely fallback from a completed tray task. The reader
covers 99 recorded services. The [controlled comparison](../../experiments/ricci_service/SCREEN.md)
checks which landing decisions survive a smaller integration step.

The [power limit](../reviews/paired-limits-2026-12-15/README.md) explains
why changing the stopping rule alone cannot reach 80% acceptance on the
harder good-change models at 300 pairs. The [plot](../reviews/progress-2026-12-15/ceilings.svg)
distinguishes observed acceptance from an upper bound.

[N116](../reviews/paired-2026-12-15/README.md) compares fixed, forced,
group and betting rules on common synthetic paths. It verifies the fixed
positive score over every admissible disagreement and shows why a late
monitor cannot correct an early decision made on repeated resets.

[N115](../reviews/verification-2026-12-15/README.md) compares changes
with frozen weights on 120 CPU Lift resets. The [plots and data](../reviews/progress-2026-12-15/README.md)
identify six losses outside a short archive probe and a seventh in the
required block. The [replay commands](../../README.md#replay-the-fixed-panel-and-paired-tests)
need no checkpoint.

The [external intake](../reviews/decision-2026-12-15/EXTERNAL.md) found
no matched compensated placement in the inspected UR5 table. The
[step coverage study](../reviews/coverage-2026-12-15/README.md) shows
how missing observations change comparison readiness. The [G1 clock study](results/g1-observation-2026-12-14/README.md)
checks whether the available sample time distinguishes applied histories.

The [G1 receiver study](results/actuator-receipt-2026-12-14/README.md)
tests a command after policy return and tracks sender availability
through acknowledgment. Its [reader](../../examples/qualification/actuator_receipt/README.md)
rechecks 28 simulations and two more runs from an installed wheel.
A later delay removed a completion that appeared under isolated timing.

The [G1 command study](results/command-delivery-2026-12-14/README.md)
follows two early stops through numerical recovery, missed deadlines and
the state updates that change a later action. The [reader](../../examples/qualification/command_delivery/README.md)
checks 158 simulations without a simulator. Neither selective retry
met the complete deadline requirement.

The [14 December G1 comparison](results/contact-transition-2026-12-14/README.md)
crosses sole contact and controller changes, then measures parking and
inspection without resetting the simulation. Its selected pair gained lift
and stayed unresolved on confirmation. The [reader](../../examples/qualification/contact_transition/README.md)
also checks a station reference change, a worker loss and solver timing.

The [14 December writer comparison](results/verified-prefix-2026-12-14/README.md)
checks which work can be reused during a campaign. It includes 18 complete
archives and a separate test where an omitted observation changes a
rejection to an unresolved result while the accepted controller stays fixed.

The [13 December slider campaign](results/succession-2026-12-13/README.md)
holds the original speed allowance fixed while the accepted controller
changes. Follow [one interrupted run](results/succession-2026-12-13/study/live.json)
or [recompute its decisions](../../examples/qualification/succession/README.md).
The [follow-up](results/succession-2026-12-13/PANELS.md) measures how the
choice of reset conditions changes the answer. It uses 174 additional
simulations on previously exposed conditions.

The [13 December inspection audit](results/sequential-audit-2026-12-13/README.md)
asks when the next review can stop. Deterministic curtailment preserves the
fixed decision for every valid completion. The sequential procedure uses fewer
labels on the exposed cases and can make errors on other draw orders. The SDK
and native implementations tie. The exact comparison covers every failure
count in a 40-episode frame.

The [13 December combined-change study](results/compound-change-2026-12-13/README.md)
tests what survives a second upgrade. Existing Nisayon, an ordinary dependency
workflow with the same composite check and full rerun reach the same 24 decisions
and make the same 46 analytic observation calls. The
[finite joint-evidence addendum](results/compound-decision-proof-2026-12-13/README.md)
tests model ambiguity, shared error and mandatory measurement obligations.
Both are authored development evidence; no complete-cost or physical advantage
is established.

The [6 December Retriever continuation](results/retriever-sync-2026-12-06/README.md)
checks synchronized timestamps through actual worker outputs. It retains the
original failures, correction, changed-condition confirmation and upstream PR.
This is native software evidence, with physical and owner-value gates unchanged.

## Current review route · 4 December 2026

Start with the [workstream map](../STATE_OF_NISAYON.md). The
[camera study](../../experiments/camera_calibration01/README.md) compares 27 fits
on 13 assigned public images, retaining the failed detection and all metric
results as unresolved. The
[numerical/control comparison](../../experiments/ricci_numerics04/README.md) publishes
1,692 captured QP instances and rejects two solver substitutions after 68 new
native runs. The earlier
[native phase comparison](../../experiments/ricci_phase03/README.md) retains
68 executions and a rejected candidate. The [predictive calculation](../EDPI_PREDICTIVE.md)
is an offline finite model, and the [physical measurement tools](../engineering/README.md)
still require calibrated hardware evidence. The [N100 public packet](https://gist.github.com/manfromnowhere143/d76ce08ce521b36bcf4c15383d71a6f3/67283ffad2d72ccb42b73096b3daac4401646dcb)
retains completed real-data model integration; it is not a pending training run.
Historical protocols below preserve their original scopes and acceptance rules.


Earlier: [26 November finite qualification and semantic-transfer reproduction](../../experiments/edpi_finite/README.md).
The four-case campaign ties the strongest conventional selectors; its
[post-hoc symmetry analysis](../../experiments/edpi_finite/SYMMETRY.md) explains why.
Raw observations, frozen source, adversarial controls and commands are published.

Earlier: [23 November source reconciliation](results/source-refresh-2026-11-23/README.md),
[producer-byte reuse regression](results/evidence-reuse-2026-11-23/README.md), and
[current FSDP source-transition proof](results/fsdp-source-transition-2026-11-23/README.md).
Each record separates executed observations, historical evidence and unrun gates.

The [16 November source review](results/source-refresh-2026-11-16/README.md)
adds pinned summaries, measured-claim reconstruction, dependency explanations and
JSON-underflow refusal. Software qualification remains separate from the
historical task outcomes below.

Nisayon began with a deployment regression that could be reproduced and
corrected in a simulator. The next question was whether its checks improved
the work of finding and confirming a repair. Two comparisons have now tested
that question at a bounded development scope. Both tied on accepted repairs;
the arm with additional checks took more measured trial time.

Work through N045 on 16 October adds native software corrections, finite probes
for causes or declared decisions, current research, and a bounded qualification
of prediction audits against complete confirmation cost.
The 23 October Kornia comparison adds separately selected software reuse with
matched decision quality. The 24 October contract experiment reuses frozen
executable semantics on another proposal and retains the exposure boundary. The
owner comparison and complete-cost advantage remain open. A new
[active-effort recorder](results/owner-effort-2026-10-24/README.md) qualifies
measurement of owner setup, review and full declared costs; no owner trial has
started. The tables below
connect the trajectory to its retained evidence.

## Results and what changed

The [2 November recovery-boundary probes](results/recovery-boundaries-2026-11-02/README.md)
distinguish finite weights from a skipped Adam update, and an acknowledged MCP
retry from a single committed effect. Source-bound CPU reproductions and ordinary
controls support those narrow contracts; independent owner value remains unmeasured.

The [fixed-budget episode audit](results/monitoring-audit-2026-10-28/README.md)
adds prospective sampling and exact finite-frame bounds alongside the descriptive
monitoring summary. Its constructed controls and budget calculation qualify the
software; independent adjudication and complete owner savings remain unmeasured.

The [28 October residual-monitoring audit](results/residual-monitoring-2026-10-28/README.md)
reanalyses 927 released robot episodes. It separates task success, missed
failures, valid-success retention and missing evidence across all available
SO-101 policy/task/session cohorts. Cross-policy associations remain exploratory;
the reusable summary does not grant deployment acceptance.

The [incomplete-label extension](results/incomplete-monitoring-2026-10-28/README.md)
quantifies what the same records leave unresolved. With known labels assumed
correct, the 65 ambiguous community outcomes permit a conditional miss rate
of 4.5%–32.7%, compared with 6.7% among labelled failures. These finite bounds
preserve missing evidence and do not establish population risk.

The [28 October native capture comparison](results/native-capture-cost-2026-10-28/README.md)
removes an extra full-model copy. Six paired runs preserve all recorded states
and image bytes while reducing median process time by 18–19%. A faster persistent
buffer fails the memory limit and remains rejected. This compares two Nisayon
implementations; complete owner-cost advantage remains unresolved.

The [24 October native continuation](results/native-continuation-2026-10-24/README.md)
qualifies two optimizer updates and fresh-process checkpoint continuation with
published LongWAM IDM weights. All 25 gates pass across two synthetic seeds;
the next update matches on both ranks. The combined candidate, instrumented
recipe, failed prefixes and complete checkpoint-retention record remain
distinct from training quality, owner adoption and comparative cost.

The [24 October read-witness experiment](results/owner-read-witness-2026-10-24/README.md)
exposes an omitted normalization-data dependency with an unmodified OpenPI
loader. New native plans retain owner-file read attempts, block observed
undeclared inputs and invalidate reuse when declared data changes. Initial and
fresh vectors confirm the controls; this is a constructed software boundary,
not an owner-cost comparison or complete dependency discovery.

The [24 October OpenPI composition](results/openpi-image-composition-2026-10-24/README.md)
qualifies two existing authors' image fixes together. All 48 common checks and
both native helper tests pass on initial and fresh inputs. A shape-correct,
pixel-incorrect control is rejected. This is software evidence, with owner
acceptance and complete-cost value still unmeasured.

| Question | Observed result | Read the evidence |
|---|---|---|
| Can a scoring-code change preserve unaffected observations? | Scoped handler bindings use three native processes versus four for the conservative executor across two exposed camera questions, with matching decisions and reexecuted confirmation. One fixed order does not establish owner savings or a timing advantage. | [Scoped implementation comparison](results/scoped-check-code-2026-10-28/README.md) |
| Can an explicit dependency model preserve scoped decisions while reusing applicable evidence? | Both workflows match six exposed normalization decisions and repeat unchanged with new confirmation vectors; native execution is faster. Independent selection and complete-cost savings remain unproven. | [Applicability model and native comparison](results/evidence-applicability-2026-10-25/README.md) |
| Can a correction survive a frozen acceptance rule? | The gripper-sign correction passed 32/32 fresh pairs under the strict obligation; invalid replay and action suppression were rejected. | [Strict first case](LIFT_PROTOCOL_V3.md), [freshness correction and confirmation](CONDITION_FRESHNESS.md) |
| Do early validity checks improve a conventional diagnostic procedure? | Both scripts accepted 6/10 assigned incidents with 569 simulator runs per arm. The additional checks changed no decision. | [Matched comparison](MATCHED_COMPARISON.md), [trace explanation](PARITY_ANALYSIS.md) |
| Does a live model make useful use of the optional audit? | On three paired repetitions of one known incident, both arms accepted 3/3 with 210 runs. No optional audit was requested. | [Bounded model comparison](BOUNDED_AGENT_COMPARISON.md), [availability and cost analysis](UNUSED_AUDIT.md) |
| Why was the D05 reset repair rejected? | It fixed the reproduction but failed the absolute progress rule on one fresh condition. Follow-up probes found no acceptable replacement. | [Failed confirmation and diagnosis](D05_CONFIRMATION_DIAGNOSIS.md) |
| Did the controller-target convention change a repair decision? | Six retained executions across three exposed pairs crossed no confirmation predicate; neither convention was selected. | [Controller-target probe and correction timing](results/decision-case-001/README.md) |
| Can the existing confirmation evidence be consumed without losing assignments or costs? | The read-only adapter retains 26 trials and 660 pairs, original units, invalid states and nested costs; statistical consumption grants no acceptance. | [Confirmation evidence adapter](results/confirmation-engine-001/README.md) |
| Can the concrete normalizer decision be reproduced numerically and survive reload? | The reduced operation, controls and reload behavior reproduce in scope. Keeping parent statistics is supported for that decision; replacing them with five-episode moments is rejected. The competent conventional workflow reaches parity. | [Normalizer execution](results/normalizer-execution-001/README.md) |
| Can a rights-qualified normalized policy be trained within the bounded local budget? | The A1 pilot executed all 100 CPU updates, exact normalization reached the learner, parameters changed and checkpoint state reloaded within the cap. This does not establish task competence. | [A1 feasibility pilot](results/a1-feasibility-001/README.md) |
| Can the A1 checkpoint run in a matching robosuite 1.5.1 task runtime? | The runtime passes its declared checks. All ten development episodes completed; only 1/10 succeeded against the required 8/10, rejecting this checkpoint as the working reference. Full historical trajectory fidelity remains limited; assessment is single-lane. | [A1 runtime qualification](results/a1-runtime-001/README.md) |
| Do matching observation shapes establish policy-transfer compatibility? | B1 reconstructs all 59 exposed observation frames exactly but its unchanged public checkpoint completes 0/10 tasks. A relative-position vector reverses direction across runtime versions. | [Reference and fidelity diagnosis](results/b1-reference-001/README.md) |
| Does correcting that physical convention restore task progress? | B2 completes 9/10 corrected versus 0/10 unchanged fresh pairs, with equal captured initial conditions, unchanged weights, no execution failures and 19,244 checked network-input witnesses. One condition remains unsuccessful. | [Semantic-transfer repair](results/b2-semantic-transfer-001/README.md) |

The scripts shared known remedies. The model comparison used one known incident,
with equal information and budgets. Neither establishes unseen-fault performance
or a complete-cost advantage. Human effort and provider charges remain unknown.
Reports below retain their original chronology, including dependencies since
resolved. The [release notes](../RELEASE.md) give the integrated state and exact
historical source versions. Fresh random conditions do not make a known fault unseen.

## Inspect or reproduce a result

Later work examines native deployment and evaluation boundaries. These results
extend the evidence base without changing the negative comparative results above.

| Boundary or decision | Latest retained evidence |
|---|---|
| Camera-slot and placeholder-budget semantics | [LeRobot #5129 / #5120 qualification](results/camera-slot-qualification-2026-10-28/README.md): two declared contracts, five matched native/SDK decisions, five portable reviews; no owner-cost advantage |
| Frozen executable contract reuse | [Kornia PR #5958 default behavior](results/contract-reuse-2026-10-24/README.md): unchanged package, matched four decisions after fresh confirmation, all 24 role outputs reproduced, 28 boundary tests; native binding/workflow 32.67 s versus Nisayon 57.04 s; new generator feature and owner value unqualified |
| Untouched software reuse and complete cost | [Kornia PR #6277 comparison](results/untouched-reuse-2026-10-23/README.md): both arms make 5/5 correct decisions; correction passes 32 fresh conditions; Nisayon takes 2.7% more solver time with 24.4% fewer counted tokens; complete-cost target unproven |
| Current native statistics change and portable review | [GR00T PR #796 qualification](results/groot-statistics-2026-10-23/README.md): 18 development and 32 fresh generated cases pass; original and wrong-fix controls rejected; no full-cost or untouched-reuse claim |
| External adoption and release verification | [Arisole 0.1.3](results/reporter-followthrough-001/README.md), [0.1.4 and Windows follow-through](results/github-followthrough-2026-10-13/README.md) |
| Terminal observations and actions | [LeRobot submission](results/terminal-observation-followthrough-001/README.md), [reported Thor reproduction and its limits](results/terminal-observation-thor-001/README.md), [EXPO-FT dispatch](results/terminal-dispatch-001/README.md) |
| Recorded identity and execution time | [Retriever native replay](results/replay-identity-001/README.md) |
| Correct accounting and public delivery | [Measured-prefix correction](results/cost-retention-001/README.md), [public delivery](results/cost-publication-001/README.md) |
| Sequential confirmation | [N-SCORE finite null counterexample, correction and submission](results/sequential-confirmation-001/README.md) |
| Competent native baseline | [Current LeRobot controls](results/frontier-baseline-001/README.md), [frontier decision](../FRONTIER_DECISION_2026-10-14.md) |
| Whole-system reassessment and release identity | [N038 system review](results/n038-system-review-2026-10-15/README.md), [Arisole 0.1.5 identity inference](results/identity-inference-001/README.md): 34/56 controls become 56/56 with a local correction; 38 native tests pass; adoption unproved |
| Ambiguity and distinguishing observations | [N039 finite identification](results/identifiability-001/README.md): six constructed mechanisms identified; competent conventional selection ties at six observations |
| Current research and decision-relevant proxies | [N041 primary-source review and CureWM scalar readback](results/n041-decision-value-2026-10-15/README.md): 20 native checks, 11 separate controls and all 12 published cells matched; no fresh robot result |
| Declared correction choices | [N042 decision probes](results/decision-probes-001/README.md): 45 controls pass; declared cost one versus four for full identification, with conventional decision grouping also one; no task acceptance |
| Async client identity | [N044 native routing](results/native-routing-001/README.md): 3/5 transport controls become 5/5 with length framing; six unchanged queue tests pass; report sent upstream; no owner task result |
| Confirmation acquisitions and cost | [N045 prediction audits](results/prediction-audit-001/README.md): exact valid-null controls, misleading-prediction failures and stronger conventional stopping. Perfect-proxy construction uses 22.105 acquisitions versus 26.840; extra work can erase the saving. No owner or robot advantage established |
| Real deployment value | [Orin owner intake](results/owner-decision-intake-001/README.md) and two later researched invitations; participation, existing deployed artifacts and a live choice remain missing at the retained 16 October readback |

Upstream adoption, contributor reports, local software results and fresh task
outcomes have different scopes. The [README](../../README.md#external-corrections-and-open-decisions)
records dated contribution states; the [research plan](../RESEARCH_PLAN.md#retained-roadmap-and-later-corrections)
sets the owner-value and repeat-use criteria.

- [Portable Lift transfer readback](TRANSFER_EVIDENCE.md) recomputes B2's paired
  outcomes and actual network-input bindings without simulator or policy loading.
- [Release commands and source archives](../RELEASE.md) reproduce both original
  scores from compact records. Full raw-store integrity checking needs the
  separately retained simulator stores.
- [Clean-install reproduction](CLEAN_REPRODUCTION.md) records the five known
  trajectories, exact outcomes and the limits of a same-host check.
- [Policy, simulator and asset terms](ASSETS.md) identify the measured stack and
  the checkpoint obtained separately from upstream.
- [Confirmation obligation](../evaluation/CONFIRMATION_OBLIGATION.md) defines
  acceptance. [Evaluator findings](../evaluation/FIRST_CASE_REVIEW.md) preserve
  the defects discovered in the checker itself and their corrections.

## Retained engineering history

| Boundary | Reports |
|---|---|
| Observation clocks and reset state | [Acquisition qualification](ACQUISITION_QUALIFICATION.md), [timing and reset calibration](FAMILY_CALIBRATION.md), [family interface](FAMILY_EXECUTION_PROPOSAL.md) |
| Earlier acceptance and its correction | [Original first case](LIFT_FIRST_CASE.md), [protocol v2](LIFT_PROTOCOL_V2.md), [integration findings](INTEGRATION_FINDINGS_V02.md), [continuation interface](CONTINUATION_INTERFACE.md) |
| Diagnostic validity and scoring | [Diagnostic qualification](DIAGNOSTIC_BOUNDARY.md), [missing-decision failure](SCORING_BOUNDARY_FINDINGS.md), [record interface](RECORD_INTERFACE.md) |
| Interruption and complete accounting | [Execution recovery](EXECUTION_RECOVERY.md), [matched comparison costs](MATCHED_COMPARISON.md#measured-costs), [model comparison costs](BOUNDED_AGENT_COMPARISON.md#identity-retention-and-cost-boundary) |
| Frozen methods and unexecuted proposals | [Development ablation](DEVELOPMENT_ABLATION.md), [screen interface and its limits](SCREEN_EXECUTION.md) |
| Normalizer population, execution and task binding | [Population binding](results/population-binding-001/README.md), [normalizer execution](results/normalizer-execution-001/README.md), [task qualification](results/task-qualification-001/README.md), [A1 training](results/a1-feasibility-001/README.md), [runtime qualification](results/a1-runtime-001/README.md) |
| Temporal queues and reset semantics | [Temporal integration](results/temporal-integration-001/README.md), [combined deadline control](results/temporal-integration-001/COMBINED_DEADLINE.md), [closeout](results/temporal-integration-001/CLOSEOUT.md) |
| Processor identity and deployment binding | [External processor decision](results/external-decision-001/README.md), [N020 portable readback](results/n020-system-review-2026-10-11/readback.json) |
| Native processor and pose contracts | [Copy-graph audit](results/eval-copy-graph-001/README.md), [native copy follow-through](results/eval-copy-native-001/README.md), [pose qualification](results/pose-contract-001/README.md) |
| Endpoint, sampling and recovery choices | [Endpoint and sampling readback](results/decision-endpoint-001/README.md), [performance-path decision](results/performance-path-001/DECISION.md) |

No assignment is removed because its injection was unsupported or its diagnosis
remained unresolved. Failed measurements, invalid controls and unsuccessful
repairs remain distinct. The [next experiment's premise](UNUSED_AUDIT.md#next-decision)
must be established before another comparison is run.
