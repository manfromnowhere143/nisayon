# Nisayon: implementation, evidence and open gates

**15 December 2026.** Nisayon investigates changes to physical-AI systems. Its
qualification software binds an engineering decision to the source, inputs,
execution and measurements that support it. Its research asks which experiments
are worth running and which predicted consequences are sufficient for a decision.
The laboratory makes those distinctions inspectable.

The [0.3.0rc11 catalog](CAPABILITIES.md) connects installed Python symbols,
command help, retained results and the web viewers. The [offline studies](reviews/sdk-catalog-2026-12-15/README.md)
recompute the Lift rejection, a continuous hold and Ricci's recorded
controller comparison. The [Thing viewer](https://nisayon.danielwahnich.dev/#view=thing)
shows a design proposal for mobile robotic hands.

[N118](reviews/hold-2026-12-15/README.md) checks a recorder plan
against a required resolution and bounds continuous peak error after
collection. Source 0.3.0rc10 handles ordered uncertain sample times and
lost readings. The examples use constructed bounds and histories.

[N117](reviews/paired-states-2026-12-15/README.md) stopped physical
intake at the missing corrected placement. The [hold calculation](reviews/paired-states-2026-12-15/HOLD.md)
shows when even a perfect extra sample would leave the decision open.
For simulated Lift records, source 0.3.0rc9 compares paired resets and
state continuity during intake. Rebuild earlier inventories from the
original record. A consistent summary still needs full adjudication.

The [paired comparison](reviews/paired-2026-12-15/README.md) separates
decisions about the recorded panel from inferences about a future reset.
A fixed test accepted 84.69% of good simulated changes at 6% disagreement
and 45.81% at 12%, with 300 independent pairs and independent retained
checks. None of the four methods met every quality requirement. A later
alarm missed early false approvals under repeated resets. Establish
independent units before testing. [Inspect the plots](reviews/progress-2026-12-15/README.md).

A [later power bound](reviews/paired-limits-2026-12-15/README.md) rules
out 80% acceptance at 300 pairs for the 12% and 18% independent models
under the same observation channel and false-approval limit. A fixed
750-pair construction clears the analytical quality requirements narrowly
on those models. The protocol and deployment requirements are unchanged.

The [fixed-weight verification study](reviews/verification-2026-12-15/README.md)
withdrew the combined agreement and cost claim in all seven development
classes. Deterministic early stopping needed fewer simulated checks than
guarded reuse at the same finite decisions. A rate gate left most cases
unresolved. Confirmation policy is unchanged. The reserve remains closed.

The [measurement screen](reviews/coverage-2026-12-15/README.md) now checks
each recorded Lift step and its assigned run. A direct scan and Nisayon
caught the same 11 damaged controls. The full evaluator had already
withheld acceptance on all 11. Only the original store exposed a missing
row when the summary was changed to agree. The external UR5 workbook
reports aggregate metrics. The corrected placement remains unmeasured
in the permitted records inspected.

The [whole-change reader](reviews/decision-2026-12-15/README.md) refused four
damaged records that previously prompted software adoption. A comparison
with unfamiliar engineers awaits enrollment. The [earlier SDK and CLI](reviews/sdk-discovery-2026-12-14/README.md)
identify retained packets, show compatibility requirements and replay
supported decisions. The [frozen sender test](experiments/results/lift-sender-2026-12-14/README.md)
reached 31 of 32 simulated lifts and failed the absolute requirement.
The simpler fixed event trigger had fewer violations at equal quota.
The [clamp example](QUICKSTART.md#run-a-change-that-fails-confirmation)
lets another engineer reproduce a separate software rejection.

The [Lift sender](../examples/qualification/lift_threshold/README.md)
in source candidate 0.3.0rc3 can recover the exact interval of
thresholds consistent with a recorded sequence of commands. A setting
chosen on three resets saved 307 updates on a subsequent 32 but delayed
six completions. [Three resets suffice](experiments/results/lift-threshold-2026-12-14/README.md)
to disprove a shared setting, even though every pair has a solution.
Both computations agreed. All conditions are now exposed.

The [next test](experiments/results/lift-threshold-2026-12-14/ORDER.md) lets that sender
choose after seeing an uncertain copy of a single policy value.
On these 32 resets, a third available setting resolved a conflict
between two earlier choices. Five resets can share a reading at the
larger error bound. Even the full threshold range then fails. The
[recipient check](../examples/qualification/lift_threshold/README.md)
uses only contemporaneous trajectories. The error model is hypothetical.

I then [froze a rule on one panel and tested it on another](experiments/results/lift-sender-2026-12-14/README.md).
On B it sent 67 fewer commands and finished 31 of 32 lifts, one more
than the reference. The remaining miss rejected it. Under a shared
quota, both a periodic schedule and a fixed event trigger had fewer
violations. The two-pair proof describes these exposed simulated
resets only. The installed reader is in source candidate 0.3.0rc4.

The [planar reference reader](../examples/qualification/planar_reference/README.md)
in source candidate 0.3.0rc2 tests a full block under one bounded
translation. A separate exact monitor agreed on all 96
[camera comparisons](experiments/results/planar-reference-2026-12-14/README.md).
The readings are in pixels. No physical accuracy or cost benefit follows.

The [drive observation example](../examples/qualification/g1_observation/README.md)
introduced in 0.3.0rc1 accepts a pinned measurement contract and capture. It can
return opposed histories and identify a separating measurement, or
explain why timing, missing labels or partial drive prevent a decision.
The [clock comparison](experiments/results/g1-observation-2026-12-14/README.md)
uses 19 exposed binary trajectories. Eleven additional simulations
test measurement agreement and the boundary of that binary model.

The [actuation study](experiments/results/g1-latch-2026-12-14/README.md)
extends the G1 record into the simulated joints. The same requested torque
and three identical drive summaries allowed opposite tray outcomes.
One pair disagreed at all three local resolutions. Neither pair disagreed
at the neighboring intervals. These sixty integrations share exposed
histories. They establish a limitation of the coarse record within that
model. Physical drive response and target execution remain open.

I also tested what a controller could do after the receiver missed
a command. A [second solve](../experiments/ricci_recovery/README.md)
recovered twelve commands without adding a completed tray service.
Using PIQP for every solve exposed two falls. A [2 mm change to
the landing target](../experiments/ricci_warning/README.md) saved
both services. An immediate request and a warning first changed the
torque at the same moment. [Timing losses](../experiments/ricci_warning/MEASUREMENTS.md#why-the-osqp-comparison-stopped)
left the comparison with retained OSQP unresolved.

The [service reader](../experiments/ricci_service/README.md) followed
99 histories through the last observed latch. Three earlier completions
used late fallbacks. Both held runs and their controls finished on the
same reset used by the three interrupted controls. Halving the integration step changed which
landing corrections worked. The retained controller's one interruption
in that screen preceded an available landing target.

The [next-release study](../experiments/ricci_schedule/README.md)
covered 40 measured G1 services. 36 finished and 22 had
complete deadline coverage through inspection. A queued sample still
had to pass through the loop before it could reach the receiver.
Keep the staged wait. No independent receiver or device output
was qualified.

[Direct encoder access](../experiments/ricci_receiver/README.md)
covered the imposed 22 ms driver delay on three exposed resets.
Of 45 measured attempts, 31 finished and 17 also met every receiver
deadline. Three stops overlapped sleep. Direct access lost ordinary
and worker-delay comparisons outside those windows. Keep OSQP A.

The [receiver study](experiments/results/actuator-receipt-2026-12-14/README.md)
extends the timer from input handoff through a separate process.
The task finished on eight of eight ordinary resets, with three late
validations. On one imposed workload a later delay prevented recovery
even with instantaneous acknowledgment. The [reader](../examples/qualification/actuator_receipt/README.md)
checks 28 simulations and a separate installed pair. In a [further run](experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
and its installed repeat, a serial receiver missed two of three fallback
deadlines. Inline preparation and a second receiver met all three with
an available input stream. Both tasks stayed unresolved. Target timing,
independent physical sensing and hardware delivery remain open.

The [command study](experiments/results/command-delivery-2026-12-14/README.md)
checks whether a correction can reach the next actuator interval and
which state changes survive a discarded output. It contains 158 simulated
trials. Both selective retry strategies completed the eight fixed-clock
tasks. No method passed the timing and task requirements. Confirmation
for this study stayed closed. A [separate installed run](experiments/results/command-delivery-2026-12-14/INSTALL.md)
confirmed that even the reduced update can exceed the remaining time.
The [engine clocks](ARCHITECTURE.md#a-command-has-a-deadline-and-an-observation-has-a-history)
model one worker and require an available local supervisor.

The [G1 contact study](experiments/results/contact-transition-2026-12-14/README.md)
keeps development admission, last observed simulation state and fresh
confirmation separate. It executes the next operation from the reached
state. The selected change improved development lift and stayed
unconfirmed on a reserved reset. A [bounded dispatch](../examples/qualification/contact_transition/README.md#check-a-station-reference)
checks whether the available measurement can distinguish commands the
station needs. The [supervised pad intake](../examples/qualification/pad_pilot/README.md)
awaits apparatus and measurement evidence.

[Successive qualification](experiments/results/succession-2026-12-13/README.md)
now runs one finite MuJoCo task with an immutable reference, a current parent,
whole-trial restart and portable decision review. Two changes advanced, two
failed protection and one remained unresolved. Fixed-stream decisions matched
all comparators. A [local session](experiments/results/verified-prefix-2026-12-14/README.md)
reduced median campaign time from 4.922 to 2.310 s with the same 63 trials.
Cumulative learning and owner value remain open.

This map reconciles the retained work across the engine, model-integration,
laboratory, Ricci and measurement workstreams. The dated
[progress journal](PROGRESS.md) preserves their history; the
[3 December publication record](experiments/results/progress-2026-12-03/README.md) identifies
the source included in that earlier update. An open scientific gate is not a pending
software merge, and a completed software campaign is not a physical acceptance.

| Workstream | Implemented or observed | Evidence | Next gate |
| --- | --- | --- | --- |
| Qualification engine | Native comparisons, declared dependencies, scoped reuse, fresh confirmation and portable review | [SDK](NATIVE_QUALIFICATION.md), [capabilities](CAPABILITIES.md), [installed CLI checks](reviews/sdk-discovery-2026-12-14/README.md) | Independently owned consequential decision, matched competent workflow and complete costs |
| Fixed-weight changes | 2,040 development executions over 120 resets. Exact early stopping matched 102/102 finite decisions using 9,843 checks. | [N115](reviews/verification-2026-12-15/README.md), [installed checks](reviews/verification-2026-12-15/COMMANDS.md) | Preserve the seven withdrawals, sealed reserve and existing confirmation rule |
| Paired rate inference | Uniform error bound for the fixed positive score at 300. Four stopping rules tested on 11 synthetic models including one invalid control. | [N116](reviews/paired-2026-12-15/README.md), [procedures](prompts/n116-paired-inference.md) | Demonstrate independent reset provenance and decision quality before a prospective cost comparison |
| External placement | UR5 tracker data identify the uncorrected positions. Observed aggregate improvements cannot decide a particular placement. | [Intake](reviews/decision-2026-12-15/EXTERNAL.md), [coverage](reviews/coverage-2026-12-15/README.md) | Matched corrected observation with independent uncertainty through recovery and the next placement |
| Successive controller changes | Two changes advanced, two failed and one was unresolved. The last accepted controller passed final confirmation. | [Slider campaign](experiments/results/succession-2026-12-13/README.md), [378 overlapping panels](experiments/results/succession-2026-12-13/PANELS.md) and [18 timed runs](experiments/results/verified-prefix-2026-12-14/README.md) | Measure restart frequency, review and complete workflow costs on an independently owned change |
| When to stop an inspection | Five methods agree on 16 authored cases. Both sequential implementations use 247 labels. A separate eight-episode case reverses the early verdict | [Inspection study](experiments/results/sequential-audit-2026-12-13/README.md), [counterexample](experiments/results/sequential-audit-2026-12-13/README.md#the-decision-that-changes) | Require a forced decision for exact agreement. Statistical stopping requires an accepted error budget and valid random order |
| Evidence after two changes | Six authored cases, 24 decisions per arm; same decisions and observation counts for existing SDK, dependency baseline and full rerun. Eight finite joint-evidence controls use the existing engine | [Combined checks](experiments/results/compound-change-2026-12-13/README.md), [finite proof](experiments/results/compound-decision-proof-2026-12-13/README.md) | No new selector justified; independent calibrated measurement and complete owner costs remain open |
| Execution receipts | New v3 plans bind completion to the declared command; optional external plan/archive pins; historical v1/v2 review retained | [Command boundary](NATIVE_QUALIFICATION.md), [November verification](experiments/results/progress-2026-12-03/README.md#execution-and-laboratory-reconciliation) | A consistent artifact cannot establish an honest producer or independently measured physical truth |
| Learned-policy transfer | B2 correction: 9/10 fresh paired simulator tasks versus 0/10 unchanged; N100: native LongWAM updates and 60 executions over 20 distinct task/state conditions | [B2](experiments/results/b2-semantic-transfer-001/README.md), [N100](https://gist.github.com/manfromnowhere143/d76ce08ce521b36bcf4c15383d71a6f3/67283ffad2d72ccb42b73096b3daac4401646dcb) | Task-specific evidence does not establish a general robot adapter, hardware transfer or economic advantage |
| EDPI experiment selection | 264 executions; seven methods; no acquisition advantage. Exact symmetry audit explains the tie | [Finite study](../experiments/edpi_finite/README.md), [symmetry](../experiments/edpi_finite/SYMMETRY.md) | An owner-defined decision where observations discriminate between valid corrections |
| Physical and serving mechanisms | Inertia/fluid proxy; 324 native serving cases; corrected reader checks 1,170 assigned arrays and refuses seven old-reader counterexamples | [Phase II](../experiments/edpi_phase2/README.md) | Fresh task confirmation and a measured decision-value comparison |
| Ricci input delivery | A direct sample covered three imposed driver delays. All eight reached shared-source delays left the receiver empty. | [Comparison](../experiments/ricci_receiver/MEASUREMENTS.md), [records](../experiments/ricci_receiver/evidence/assessment.json) | Measure whether the receiver and source can keep their schedule across a late simulation step |
| Ricci service deadlines | Of 392 required backups after startup, 375 were ready, 16 late and one uncertain. All eight new attempts on one reset finished. | [Reader](../experiments/ricci_service/README.md), [evidence](../experiments/ricci_service/evidence/verification.json), [reconstruction](../experiments/ricci_service/REPRODUCE.md) | See the measured input comparison above |
| Ricci after a missed command | A 2 mm landing correction saved two full PIQP services. A transfer check and immediate response changed the same two commands. All three paced OSQP attempts ended on timing losses. No fresh enrollment or change to the default. | [Action windows](../experiments/ricci_warning/README.md), [worker timing](../experiments/ricci_warning/MEASUREMENTS.md), [replay](../experiments/ricci_warning/REPRODUCE.md) | Separate worker delays from driver delays on the retained OSQP controller before testing a warning on fresh resets |
| Ricci numerical recovery | The receiver validated all 12 PIQP retries on time. The simulator applied each one interval later. The original fallback and both selective policies finished the same 6/8 services. PIQP throughout finished 5/8 with two falls. Keep the default. | [Paired outcomes](../experiments/ricci_recovery/README.md), [costs](../experiments/ricci_recovery/MEASUREMENTS.md), [single lost replies](../experiments/ricci_recovery/FOLLOWUP.md) | [Landing study](../experiments/ricci_warning/README.md) traced both falls to loss of reliable left support. The benefit over OSQP remains open |
| Ricci deadlines | Six fresh paired G1 resets. Batch finished 6/6, fixed 4/6 and budget 5/6. Both alternatives eliminated missed starts. All three stops ended at the same right ankle bound. | [Recorded clocks and services](../experiments/ricci_deadline/README.md), [offline constraints](../experiments/ricci_deadline/FOLLOWUP.md) | [Numerical retries](../experiments/ricci_recovery/README.md) met the deadline without improving task completion |
| Ricci solver memory | Ten paired G1 resets. Restoration finished 8/10 services. Feedback alone, clearing and always starting cold each finished 9/10. The original finished 7/10 and remains the default. | [N122](../experiments/ricci_state/README.md), [timing](../experiments/ricci_state/MEASUREMENTS.md#eight-terminal-sequences) | [Worker timings](../experiments/ricci_deadline/README.md) separated those delays. A gain over the unchanged controller is still unproven |
| Ricci reference dynamics | 202 original episodes; 17/28 completion tie. RB-02 adds 34 runs, timing diagnosis and nine feasible witnesses for rejected terminal QPs | [Brain 01](../experiments/ricci_brain01/README.md), [RB-02](../experiments/ricci_brain02/README.md) | Numerical validity and nominal regression before a new controller candidate |
| Explicit phase semantics | 68 new runs; original 14/34, candidate 19/34, with three lost completions and five candidate censored cases | [Phase 03](../experiments/ricci_phase03/README.md) | Candidate rejected; explain losses, then freeze fresh confirmation |
| Numerical/control qualification | 1,692 captured QP instances; eight solver configurations; 68 new native runs | [Numerics04](../experiments/ricci_numerics04/README.md) | PIQP passes the captured numerical screen but both native substitutions regress; neither is promoted |
| Predictive sufficiency | Exact finite joint-scenario regret and absolute-loss bounds, explicit admissibility, retained ties and witnesses | [Mathematics and API](EDPI_PREDICTIVE.md) | Justified scenario coverage, counterfactual coupling and measured execution fidelity |
| Physical instrumentation | Offline UR capture audit, bounded clock mapping, scalar measurement and repeatability checks | [Interfaces](engineering/PHYSICAL_INTERFACES.md), [repeatability](engineering/MEASUREMENT_REPEATABILITY.md) | Actual hardware inventory, calibration, independent references and a physical experiment |
| Camera calibration research | Nine configurations, 27 fits, 216 checked pose hypotheses; failed acquisition retained | [CameraCalibration01](../experiments/camera_calibration01/README.md), [assessment](engineering/CAMERA_CALIBRATION.md) | All metric results unresolved; real camera, independent dimensions/workspace/timing checks and fresh confirmation required |
| Laboratory and interface | Retained replay, bounded local contact protocols, Ricci inspection, Home, Products and Film | [Application](../apps/instrument/README.md), [interface status](ui/README.md) | Physical-device acceptance and browser support for newer verification contracts remain separate |
| Remote execution | Two bounded CPU pilot executions with local verification and retained failed setup | [Scope](experiments/results/progress-2026-12-03/README.md#execution-and-laboratory-reconciliation) | No production cloud service, trusted-host guarantee or complete-cost advantage established |
| External engineering | Retriever #3, #23 and #29 merged. LeRobot author adoption and requested rerun are verified and delivered. GR00T terminal-metadata amendment passes 39 relevant tests with one skip per Gymnasium version | [Contribution review](contributions/review-2026-12-07.md), [LeRobot](experiments/results/lerobot-sharded-2026-12-06/README.md), [GR00T](experiments/results/groot-terminal-2026-12-06/README.md) | GR00T adoption, LeRobot maintainer acceptance, physical validity and independent owner value remain separate gates |

## How the work fits together

```mermaid
flowchart TB
    accTitle: Nisayon workstreams and their common evidence boundary
    accDescr: Measurements, combined-change inspections and native execution feed qualification. A fixed or early stop can change the inspection verdict. Camera metrics remain unresolved. Predictive analysis supplies conditional bounds. Predictor integration is proposed. N115 tests a fixed panel. N116 tests rate models. A landing correction saved two simulated PIQP services. Three OSQP attempts stopped on timing losses. Independent reset provenance and a matched owner comparison remain open.
    M["Physical measurements<br/>calibration · clocks · missingness"] --> Q
    AB["Combined changes<br/>joint check · reuse<br/>fixed or early stop"] --> Q
    X["Native execution<br/>source · inputs · actual commands"] --> Q
    H["Supplied joint scenarios"] --> P["Finite predictive analysis<br/>regret · loss · admissibility"]
    P -. "proposed predictor integration" .-> Q["Qualification engine<br/>applicability · checks · confirmation"]
    Q --> E["Retained evidence<br/>results · failures · costs"]
    C["Camera model comparison<br/>software checks · metric unresolved"] ---> E
    E --> L["Laboratory and portable review<br/>inspect the declared scope"]
    E --> G1["Ricci · G1 simulation<br/>2 mm correction saved two PIQP services"]
    G1 --> OSQP["OSQP comparison unresolved<br/>three timing stops"]
    E --> F["N115 · finite panel<br/>exact stop matches all decisions"]
    F -. "separate sampling question" .-> R["N116 · rate models<br/>no method passes all gates"]
    E -. "new measured change required" .-> O["Independent owner comparison<br/>decision quality + complete work"]
    R --> B["300 pairs · power limit<br/>below 80% at 12% and 18%"]
    B -. "check reset identity first" .-> O
    O --> V["Freeze the procedure<br/>test an untouched incident"]
```

The arrows describe explicit inputs and review paths. They do not introduce an
autonomous dispatcher or a hardware-control channel. Simulator truth, native
software output, independently calibrated measurements and authored imagery
retain their different meanings throughout the system.

## Product names and present availability

The interface presents five product directions. **Nisayon Engine** is a developer
preview; current-source protocols exceed the unchanged 0.2.0 wheel's scope.
**Nisayon Cloud** and **Nisayon Skills** are planned. **Ricci Intelligence** is a
research direction. **Ricci** is an unvalidated hardware concept using a Unitree
G1 reference model for the retained dynamics experiments. The **Laboratory** is
an implemented inspection and bounded-experiment surface, not an autonomous robot.

The [25-subsystem engineering register](engineering/FRONTIER_2026-12-03.md) remains
in progress. Its [source records](engineering/sources-2026-12-03.json) supply dates, versions, inspected portions,
comparators and limits. Registration, software tests and publication do not
establish frontier superiority. The next physical study must first demonstrate
that its measurement process can distinguish an intervention from ordinary
variation. Numerical and owner-value obligations remain open in parallel.
