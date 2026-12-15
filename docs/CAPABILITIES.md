# What you can use

**Current source, 15 December 2026 · 0.3.0rc11.** The [workstream map](STATE_OF_NISAYON.md)
separates implemented APIs, completed experiments and proposed products. The
0.2.0 wheel retains its tagged scope. Use current source for the later contracts.

## Find the right interface

Run `nisayon discover` for a short starting menu. After installation, these
queries work without Git. Source records refer to a public snapshot.
The three [bundled studies](reviews/sdk-catalog-2026-12-15/README.md)
need only the base install.

| Question | Command | What you get |
| --- | --- | --- |
| Did the change preserve the early lift? | `nisayon study lift` | Scores from 120 pairs of height traces |
| Can the recorder exclude a violation? | `nisayon study hold` | Attainable peak bounds on a constructed record |
| Should Ricci keep its controller? | `nisayon study ricci` | Counts from 50 simulated tray services |
| Where is the Ricci research API? | `nisayon discover N119` | Source guide to the separate G1 environment |
| What can I use from Python? | `nisayon discover --kind sdk` | Qualified names and local help commands |
| How do I trace a result? | `nisayon discover --kind research paired` | Evidence guides pinned to a public commit |
| Which workspace tools require a checkout? | `nisayon discover --access workspace` | Local commands and prerequisites |
| What can I inspect in the browser? | `nisayon discover --kind web` | [Thing](https://nisayon.danielwahnich.dev/#view=thing), [Ricci](https://nisayon.danielwahnich.dev/#view=concepts) and [the Panda laboratory](https://nisayon.danielwahnich.dev/#view=lab) |

Thing presents a mobile hand design study. The laboratory displays
recorded experiments. The Ricci viewer illustrates an assembly and
separately displays simulated G1 records. Viewing them provides no
physical qualification or control interface.

Use `nisayon discover --all` for the full list. Search matches word starts
across fields, ignores case and treats underscores and hyphens alike.
Every term must match. Results prioritize exact names. Use `--details`
to include the guide and prerequisites. The `command` field can be a
help invocation, a template with placeholders or a URL. Treat it as a
suggestion to read. Never feed catalog output to a shell automatically.

### Python and automation

`nisayon.review.discover()` and `nisayon discover --json` retain the
seven-field entry shape. `nisayon.review.catalog()` and
`nisayon discover --details --json` also return `kind` and `access`.
Both functions accept the same search terms and keyword filters.
Access describes the interface. Check `requires` before running a task.
For instance, a base reader may need a separately pinned packet or
matching checker. A source guide may need its own runtime.

```python
from nisayon.review import catalog

for row in catalog("hold", access="base"):
    print(row["kind"], row["name"], row["requires"])
```

The [confirmation example](QUICKSTART.md#run-a-change-that-fails-confirmation)
runs in the base package. The Python interfaces `nisayon.qualification`
and `nisayon.review` ship typing markers. The [earlier compatibility study](reviews/sdk-discovery-2026-12-14/README.md)
records the original packet boundaries.

## Review a change

Use the [whole-change review](reviews/decision-2026-12-15/README.md)
to reconcile investigation with confirmation. The [inventory screen](reviews/coverage-2026-12-15/README.md)
checks coverage through the last required step. The [installed source checks](reviews/verification-2026-12-15/COMMANDS.md#installed-results)
bind readers to the matching checkout.

The [finite panel and paired tests](../README.md#replay-the-fixed-panel-and-paired-tests)
are reproducible research. The comparison leaves existing confirmation
requirements in place. No tested method met every quality gate.

Use [the frozen Lift sender study](experiments/results/lift-sender-2026-12-14/README.md)
in 0.3.0rc4 to check what a rule chosen on one set of resets did on
another. The installed reader separates failures at the exact input
from additional failures possible under a bounded copy error. The
protocol applies to the simulated five-setting menu.

Use [the Lift threshold example](../examples/qualification/lift_threshold/README.md)
in 0.3.0rc3 to find which settings reproduce a recorded sequence of
updates under the stated deterministic assumptions. A second reader
[checks a conflict across resets](experiments/results/lift-threshold-2026-12-14/README.md)
from the commanded inputs and observed heights. Changing the sender,
model or reset changes the question.

Use [planar review](../examples/qualification/planar_reference/README.md)
in 0.3.0rc2 to test whether a single uncertain translation can explain a
block of readings. A recipient can check the result from the pinned input
and a short proof. The caller supplies the measurement model and bounds.

To [review a measured drive record](../examples/qualification/g1_observation/README.md),
use `nisayon.instrumentation.drive` from 0.3.0rc1. A pinned portable
packet keeps the captured bytes, clock contract and context-specific
labels. This bounded offline decision gives no deployment approval.

For automation, [read the qualification result](REVIEWER.md#read-the-decision)
before acting on the exit code. The [installed-wheel checks](reviews/sdk-cli-publication-2026-12-13/README.md)
exercise both commands, including malformed confirmation inputs.
The [inspection example](../examples/qualification/sequential_audit/README.md)
uses existing checks. It compares exhaustive review, stopping once the answer
is forced and stopping under an explicit statistical error budget.

## Bound command receipt and sender availability

[review_receipts](../src/nisayon/engine/actuator_receipt.py) uses
paired identities and dispatch and reply times to bound validation.
You can supply a verified shared clock or a relative rate envelope.
A missing receipt or an interval crossing the deadline stays unresolved.
The [two-process example](../examples/qualification/actuator_receipt/README.md)
checks both the output chosen and the next release that could start.
The [G1 actuation comparison](../examples/qualification/g1_latch/README.md)
checks per-step generalized actuator force against a held command.
The engine can enumerate compatible binary loss histories over up to
ten equal steps, with optional exact moments and a bound on incorrect
readings. An incomplete or divided outcome table stays unresolved.

A socket receipt cannot establish a physical actuator response.

The [outage check](../examples/qualification/actuator_receipt/README.md#block-a-proposal)
compares a serial receiver, a separate process and direct calculation
on a live simulated sensor stream. It keeps each release deadline fixed
when a new reading arrives late.

## Review a command deadline

Use [CommandClock and PendingClock](../examples/qualification/command_delivery/README.md#use-the-command-clocks)
to step through periodic releases with one worker. Their separate
readers reject a late or stale source. A ready output still needs the
controller’s own approval. The [G1 example](experiments/results/command-delivery-2026-12-14/README.md)
checks the original trajectories, numerical retries, omitted releases,
filter state and contact references. Timing on the intended deployment
and the physical meaning of its readings remain unverified.

## Change contact and control together

The [G1 example](../examples/qualification/contact_transition/README.md)
uses `nisayon.engine.contact_transition` for enrollment, execution,
inspection and export. The separate `nisayon.engine.contact_review` module
checks a campaign against its checkpoint. A development promotion, an
observed configuration and final confirmation answer different questions.
The [result](experiments/results/contact-transition-2026-12-14/README.md) is simulation only.
`nisayon.engine.contact_reference` can compute a common dispatch for a
bounded height reading. Its intervals require external justification.

## Measurement and predictive research interfaces

| Interface | Input and result | Boundary |
| --- | --- | --- |
| `nisayon.instrumentation` | Existing numeric UR capture bytes, bounded clock markers and scalar observations | Offline audit; no socket, robot command or inferred calibration |
| `audit_repeatability` | Planned trial IDs, bounded readings, shared stable reference and declared limits | Finite observed spread/error bounds; missing attempts remain unresolved; no population coverage |
| `assess_predictive_sufficiency` | Joint scenario losses and explicit action admissibility | Exact finite regret/absolute-loss bounds, all tied candidates and witnesses; model coverage remains a premise |

Read the [measurement contract](engineering/PHYSICAL_INTERFACES.md),
[repeatability mathematics](engineering/MEASUREMENT_REPEATABILITY.md) and
[predictive boundary](EDPI_PREDICTIVE.md) before interpreting their outputs.
The physical pilot and a deployable predictive controller remain unqualified.

Current native v3 plans also share the command declaration between execution and
assessment. `inspect_run(..., expected_plan_sha256=...)` checks an external
assignment pin; archive verification can additionally bind the expected archive.
Historical v1/v2 records retain their own obligations. A consistent receipt cannot
prove that an untrusted producer actually performed the recorded operation.

The supported product entry point is `nisayon.qualification`, with the thin
`nisayon-qualify` CLI. The rest of the repository contains bounded experiment
engines, assessment functions and development tools. An importable function is
not automatically a supported adapter for arbitrary deployments.

## Native software qualification

| Operation | Python interface | CLI | Boundary |
| --- | --- | --- | --- |
| Prepare an exposed example | Example files include a complete SDK script | `example DIRECTORY` | Creates new files; no owner code execution |
| Declare a comparison | `CaseSpec.read`, `CaseSpec.from_dict` | Case JSON supplied to `plan` | Reference, candidate, negative control, at most 32 probes, explicit oracle and premises |
| Select owner/runtime/output | `ExecutionContext.from_project` | `--project`, `--python`, `--out` | Local trusted Python; no sandbox or hardware backend |
| Freeze identities | `plan_change` → `ExperimentPlan` | `plan` | Reads declared identities; does not run owner code |
| Execute | `run_plan` → `RunEvidence` | `run` | Fresh synchronous Python process per role/probe; attempts and interrupted prefixes retained |
| Assess | `assess_change`, `inspect_run`, `evidence_at` | `inspect` | Exact/numerical software relation; deployment remains unresolved |
| Check reuse | `assess_reuse` | `reuse` | Procedure, observations and verdict applicability distinguished; no automatic acceptance |
| Explain dependency changes (current source) | `DependencyModel`, `EvidenceState`, `plan_applicability`, `record_check` | `applicability` | Reviewed explicit graph, verified receipts and mandatory fresh confirmation; no inferred dependencies or acceptance |
| Package review | `export_run` | `export` | Bounded original records, including logs and paths; no automatic redaction or upload |
| Recompute review | `inspect_bundle` | `review` | No original owner environment required; integrity is not authenticity |

`Assessment.record()` exposes decision, validity, obligations, comparisons,
attempts and known/unknown costs. `Assessment.write()` refuses overwrite through
the evidence writer. `CaseSpec`, `ExperimentPlan`, `RunEvidence`, `Assessment`
and `ExecutionContext` are all public exports. The
[interface guide](NATIVE_QUALIFICATION.md) specifies their premises and schemas;
[portable review](PORTABLE_REVIEW.md) specifies the transport.
The [applicability guide](EVIDENCE_APPLICABILITY.md) documents the current-source
planner, its model/review/receipt schemas and the native comparison. The stable
v0.2.0 wheel retains its existing interface.

## Native episodes and composed checks (current source)

These additions require the current checkout; they are not in the tagged
v0.2.0 wheel.

| Operation | Interface | Boundary |
| --- | --- | --- |
| Freeze, execute, assess and export a software case | `qualification.workflow.qualify`, `qualify` | Explicit trusted owner code; unresolved deployment authority |
| Compose investigation and confirmation | `qualify_change`, `qualify --confirmation`, `review-change` | Frozen matched criteria and local condition non-reuse; not blinding or independent adjudication |
| Execute reviewed dependency checks | `execute_checks`, `inspect_checks`, `export-checks`, `review-check-bundle` | Bound snapshots and optional partial execution; unknown dependencies withhold affected checks; trusted handlers |
| Continue portable check evidence | `import_check_bundle`, `import-check-bundle` | Required expected digest, exact-checker reconstruction, new evidence root; current inputs and fresh confirmation still required |
| Summarize a pinned check packet | `summarize_check_bundle`, `summarize-check-bundle` | Reconstructed execution and costs; semantic outcome unadjudicated |
| Recompute a measured relation | `reassess_check_measurements`, `review-check-measurements` | Frozen explicit contract and complete saved-assessment comparison; no task acceptance |
| Explain recorded check selection | `explain_check_bundle`, `explain-check-bundle` | Declared graph, prior/current identities, planned versus attempted work; no causal inference |
| Reconstruct paired task records | `assess_native_task`, `native-task`, `review-native-task` | Exposed N100-format records; shared-producer measurement limits |
| Capture native goal measurements | `MujocoOnRecorder`, `capture_libero_success`, `review-native-measurement` | Qualified serial MuJoCo/LIBERO `On` profile and explicit numerical runtime |
| Execute and replay bounded episodes | `execute_libero_window`, `review-native-execution` | LIBERO/LeRobot step paths, Euler physics and frozen endings; no independent policy/controller rerun |

Reused check observations now preserve the exact verified producer bytes through
review and portable continuation. The [independent regression](experiments/results/evidence-reuse-2026-11-23/README.md)
checks valid JSON representations, calibration invalidation, tamper reacquisition
and unknown-input refusal. Dependency completeness remains an owner premise.

New native plans use `cpython_bound_reads_v2`: an observed unbound external
read leaves qualification unresolved. Legacy evidence retains its recorded
policy. The Python hook is not universal I/O coverage. See the
[declared calibration example](../examples/qualification/executable_checks/README.md).

The [native evidence summary](experiments/results/native-episodes-2026-10-27/README.md)
records controls, failures, costs and remaining assumptions. The
[quickstart](QUICKSTART.md) and [native guide](NATIVE_EXECUTION.md) give the commands.

## Other implemented research interfaces

| Family | Location | Access and current limit |
| --- | --- | --- |
| Closed-loop robot experiments | `nisayon.engine` bounded runtime/adapter modules | Pinned protocols and assets; no general SDK simulator dispatch |
| Successive controller changes | [Slider example](../examples/qualification/succession/README.md), `nisayon.engine.succession`, `nisayon.engine.succession_review` | Local CPU MuJoCo study. Freeze requirements, resume at trial boundaries and recheck an exported history against an external checkpoint. An optional [CampaignSession](../examples/qualification/succession/README.md#reuse-a-verified-history) reuses verification of unchanged receipts in one process. The software SDK keeps its separate verdict. |
| Fresh paired confirmation | `nisayon.engine.confirmation_service` | Existing finite obligation; no automatic sequential stopping |
| Phase II physical and serving probes | [Frozen sources and raw observations](../experiments/edpi_phase2/README.md) | Scoped dependency/contract measurements and assigned-input readback; no general adapter, owner acceptance or new acquisition advantage |
| Camera calibration comparison | [CameraCalibration01](../experiments/camera_calibration01/README.md), [assessment](engineering/CAMERA_CALIBRATION.md) | 27 fits and 216 checked pose hypotheses on public images; isolated research code, with all metric qualification unresolved |
| Ricci numerical/control comparison | [Numerics04](../experiments/ricci_numerics04/README.md) | Captured-QP reproduction and 68 new native runs; numerical screening passes, both controller substitutions regress, no controller promotion |
| Probe and correction-choice calculations | `nisayon.engine.identifiability` | Supplied finite hypotheses/predictions/costs; does not discover causes or run a robot |
| Temporal and lifecycle checks | `nisayon.engine` temporal modules | Scripted clocks and source-bound native checks; not a universal timing backend |
| Evidence and task assessments | `nisayon.evaluation` | Each assessor's declared protocol and data; not interchangeable success oracles |
| Complete-cost comparison | `nisayon.engine.cost_target`, evaluation cost modules and [cost target](COST_TARGET.md) | Unknowns and false acceptances retained; twofold savings unproven |
| Training continuation investigations | [retained continuation](experiments/results/native-continuation-2026-10-24/README.md) | Source-specific experiments; no generic training service in the SDK |
| Workspace and shared memory | `nisayon`, `nisayon-mcp` | Repository context, retained command attempts, notes and checkpoints |
| Browser instrument | [Nisayon](https://nisayon.danielwahnich.dev/) | Recorded scenes, older native packets and summary/measurement/explanation JSON in current source; native bound-read/check archives require Python/CLI review |

The complete code map and scientific boundaries are in
[architecture](ARCHITECTURE.md). The [16 November research assessment](FRONTIER_REVIEW_2026-11-16.md)
explains the current comparison and the evidence still needed.
General dependency inference, learned experiment selection, arbitrary robot
adapters, cloud job execution and enterprise tenancy remain proposed.

## Upstream investigation (current source)

`python -m nisayon.engagement_agent` prepares a packet; `--run-once` invokes one
bounded worker. Checked proposals remain subject to review. The
[investigation guide](ENGAGEMENT_INVESTIGATIONS.md) describes citation limits,
repeat-job handling, the executed pilot and the cost still to establish.

V2 proposals require predicted observations, oracle obligations, minimum execution
and cost estimates with explicit unknowns. These are completeness checks;
semantic correctness and experimental validity remain unadjudicated. The
[exposed comparison](experiments/results/investigation-design-2026-11-02/README.md)
matches a competent ordinary checklist and establishes no cost advantage.
