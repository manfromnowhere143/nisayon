# Try native qualification

The exposed normalization example requires no model download, simulator or GPU.
It checks a local software relation and leaves deployment unresolved.

## Start with the recorded evidence

From the current source tree, install once with uv. These commands also work
outside a checkout when the 0.3.0rc11 wheel is installed. Each study runs
offline, without a simulator or a write to the working directory.

```sh
uv sync --frozen --no-dev --python 3.12
.venv/bin/nisayon discover
.venv/bin/nisayon study lift
.venv/bin/nisayon study hold --json
.venv/bin/nisayon study ricci
.venv/bin/nisayon discover ricci --details
```

The Lift change clears the final height requirement but misses the early
one. The hold admits both an acceptable and a violating history. Ricci
kept the existing controller. Exit 0 means the calculation finished.
Read `decision` for its conclusion. All three leave deployment unresolved.

```python
from nisayon.review import catalog, study

report = study("lift")
assert report["decision"] == "reject"
print(report["details"]["early_loss_blocks"])
for entry in catalog("ricci", kind="research"):
    print(entry["scope"], entry["command"])
```

[Inspect the inputs and limits](reviews/sdk-catalog-2026-12-15/README.md).
For your own software, start with the paired investigation below.

## Run a change that fails confirmation

Use the **0.3.0rc11 developer preview from source** for this example.
The [v0.2.0 prerelease](#install-v020) predates it. Start at the
repository root with uv, Python 3.12 and unused output paths.

```sh
uv sync --frozen --no-dev --python 3.12
.venv/bin/nisayon --version
.venv/bin/nisayon doctor --installed
.venv/bin/nisayon discover confirmation
.venv/bin/nisayon-qualify example clamp-owner --clamp
.venv/bin/nisayon qualify clamp-owner/case.json --project clamp-owner \
  --confirmation clamp-owner/confirmation.json --condition-store clamp-conditions \
  --out clamp-run
```

Expect **exit 1** on the last command. The candidate clips each
normalized value at 2. Both initial probes fit. On the separate
input `[40, 0, 10]`, the first output should be 3. The saved stages
read `adopt`, then `reject`. These are exposed software inputs.
Deployment remains unresolved.

Keep the receipt digest at the producer. Give the reviewer that digest
through a separate trusted channel, together with a read-only copy of
the records. For this local exercise the same shell plays both roles.

```sh
PIN=$(shasum -a 256 clamp-run/receipt.json | cut -d ' ' -f 1)
.venv/bin/nisayon review clamp-run/receipt.json --change --sha256 "$PIN"
```

Expect exit 1 and a whole-change rejection. Do not use a digest calculated
from an incoming file as authority for that file. The [receipt comparison](reviews/decision-2026-12-15/README.md)
covers wrong pins and incomplete records. For detailed local inspection use
`.venv/bin/nisayon-qualify review-change clamp-run`. To review just one stage, retain its
`stage_reviews.confirmation.bundle_sha256` separately and substitute it
for `SHA256` below. Identification alone supplies no trusted digest.

```sh
.venv/bin/nisayon review clamp-run/confirmation.nisayon.zip --identify
.venv/bin/nisayon review clamp-run/confirmation.nisayon.zip --sha256 SHA256
```

For an installed Python example, the compatibility table and a pinned
[archive replay](reviews/sdk-discovery-2026-12-14/README.md), use the
linked snapshot for the historical procedure. An archived study can require additional files
or a particular checker. The default example remains unchanged.

For the current checkout, see the [decision diagram](REVIEWER.md#read-the-decision)
and [installed-wheel procedure](reviews/sdk-discovery-2026-12-14/README.md).
For a finite inspection after a change, the
[audit example](../examples/qualification/sequential_audit/README.md) includes
an interrupted review, a pinned continuation and a separate reader.

For a current source checkout, start with the [reviewer proof](REVIEWER.md): one
command exercises adoption, rejection, missing-evidence refusal and portable
review. Its installer and reader must come from the same source revision.

The released-wheel walkthrough below requires no Git checkout. Use a new
directory and Python 3.12 on macOS or Linux. Python 3.13 is allowed by the adapter;
the release's retained installation check uses 3.12. The immutable
[v0.2.0 guide](https://github.com/manfromnowhere143/nisayon/blob/v0.2.0/docs/QUICKSTART.md)
also remains available. Current-source extensions follow the release walkthrough;
the wheel does not contain those newer commands.

## Check a frozen sender from 0.3.0rc4 source

From the checkout root, verify three archives without a policy or simulator.

```sh
D=docs/experiments/results/lift-sender-2026-12-14
uv run --frozen python -m nisayon.engine.lift_budget "$D" --sha256 5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e
```

Inspect `original.robust` for the lost and gained resets. The rule
misses one required lift. The [study](experiments/results/lift-sender-2026-12-14/README.md)
explains the two conflicts and gives the clean installation procedure.
This path is absent from the v0.2.0 prerelease.

## Check a learned policy change from 0.3.0rc3 source

Run `uv run --frozen python -m examples.qualification.lift_threshold.check`
at the root. Each pair of three simulated lifts has a working setting.
The [installed reader](../examples/qualification/lift_threshold/README.md)
can check why no single setting works for all three without the
simulator or the policy. [Inspect the original test](experiments/results/lift-threshold-2026-12-14/README.md)
before transferring that conclusion to another sender.

## Check one calibration assumption introduced in 0.3.0rc2

The [planar walkthrough](../examples/qualification/planar_reference/README.md)
checks an image where every pair of residuals can fit but the entire
block cannot. The supplied proof returns `violated` and exits 1 as
expected. Review runs offline without a camera or simulator.

## Try applied-drive review introduced in 0.3.0rc1

The [six-record walkthrough](../examples/qualification/g1_observation/README.md)
builds the candidate, installs it outside Git and checks a simulated
tray task from pinned observations. It includes a contradiction and
two histories that call for different decisions. No GPU or simulator
is required for review. The v0.2.0 installation below predates this path.

## Install v0.2.0

The [release](https://github.com/manfromnowhere143/nisayon/releases/tag/v0.2.0)
contains the wheel, source distribution, runtime lock and SHA-256 list. The
installation file pins the wheel and every runtime dependency with hashes.
Historical v0.1.0 predates the qualifier and remains unchanged.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r \
  https://github.com/manfromnowhere143/nisayon/releases/download/v0.2.0/requirements-install.txt
.venv/bin/nisayon-qualify example owner-project
```

The example command creates `case.json`, `policy.py` and `sdk_example.py` in a
new directory. It refuses an existing directory and does not run owner code.
Inspect these small files before executing them. No package is installed into
an existing robotics environment by these commands.

## Run with the CLI

Use the tagged v0.2.0 commands below with the environment just installed. They
keep planning, execution, assessment and portable review explicit:

```sh
.venv/bin/nisayon-qualify plan owner-project/case.json \
  --project owner-project --out run-001 --plan plan-001.json
.venv/bin/nisayon-qualify run plan-001.json
.venv/bin/nisayon-qualify inspect run-001
.venv/bin/nisayon-qualify export run-001 --out review-001.nisayon.zip
.venv/bin/nisayon-qualify review review-001.nisayon.zip
```

Planning prints `execution: not_started`; `run-001` does not yet exist. Running
creates six native attempts: reference, negative control and candidate on each
of two inputs. The expected result is `software_decision: adopt`,
`execution_validity: valid`, and `deployment_decision: unresolved`. The negative
control reverses one action component; the assessor must detect it.

Tagged v0.2.0 packets and older `cpython_owner_reads_v1` plans can open in the
[software review interface](https://nisayon.danielwahnich.dev/#view=qualify).
The current browser reader rejects `cpython_bound_reads_v2` and declared-check
bundles. Review those with the current Python/CLI commands; their import into the
browser remains unsupported. Current browser source separately reads the
[bounded summary, measurement and explanation JSON projections](PORTABLE_REVIEW.md#connect-the-instrument).
Those saved records do not authenticate themselves. For supported native packets, the browser checks
transport bytes and shows the saved assessment. The Python
`review` command independently recomputes the assessment from retained records;
this means a separate calculation, not an independent person or organization.
Neither executes the owner project during review. Local file import is not an
upload. Export preserves original inputs, logs and paths: inspect the contents
before sharing your own case.

## Use the Python SDK

The installed example contains a complete importable workflow, including review:

```sh
.venv/bin/python owner-project/sdk_example.py --out python-result-001
```

Its core is:

```python
from nisayon.qualification import (
    CaseSpec,
    ExecutionContext,
    plan_change,
    run_plan,
    assess_change,
)

case = CaseSpec.read("owner-project/case.json")
context = ExecutionContext.from_project("owner-project", output_dir="python-run-002")
plan = plan_change(case, context=context)
evidence = run_plan(plan, context=context)
assessment = assess_change(case, evidence)
print(assessment.record())
```

## What is inside a completed run?

```text
run-001/
  plan.json                 frozen case, identities, probes and assignments
  reference-offset/         first reference call
    intent.json             request identity retained before execution
    request.json            exact input, target and declared sources
    observation.json        output, native calls, reads and environment
    record.json             completion/failure, arguments and measured time
    stdout.txt, stderr.txt  original logs
  reference-fractional/     second reference call
  negative_control-offset/  deliberate wrong-sign control
  negative_control-fractional/
  candidate-offset/
  candidate-fractional/
  completion.json           runner outcome and bounded elapsed measurement
  manifest.json             exact member digests
  seal.json                 plan and manifest identities
```

`inspect` computes the assessment; adding an assessment file inside the sealed
store would invalidate its membership. Keep assessments, plans and review files
outside the store. A completed process is not automatically a valid experiment.
Missing human, setup and provider costs remain unknown; nested runner/attempt
time must not be added together.

## Exercise rejection and reuse

Copy `case.json` to a new case and change only the candidate callable to
`wrong_sign`. Freeze it to a new plan and run directory. Expect a valid software
`reject` and CLI exit 1. Exit 3 means unresolved; exit 2 indicates an invocation
or malformed-input error. Read the JSON outcome rather than treating every
nonzero exit as the same event.

On current source, both qualification commands reject malformed declarations
before creating a run or reserving confirmation conditions. For example,
`contract.kind` must be a string. A JSON array in its place produces a
diagnostic on standard error and no decision on standard output. Argument
syntax errors use argparse's usage text. Python callers should handle
`ValueError` and `TypeError` when parsing a declaration and `OSError` when
reading a file.

To inspect applicability without rerunning:

```sh
.venv/bin/nisayon-qualify plan owner-project/case.json \
  --project owner-project --out unused-run --plan reuse-plan.json
.venv/bin/nisayon-qualify reuse run-001 reuse-plan.json
```

With unchanged declared identities, the old verdict can remain applicable to
the same scoped claim. This creates no new execution and grants no automatic
acceptance. A changed source, data dependency, environment, oracle or population
requires the corresponding new evidence.

For your own comparison, declare trusted synchronous Python entry points,
source/data/lock files, a competent reference, a deliberate failure control,
inputs and justified expected outputs. Keep the interpreter and project explicit.
Behavioral and action-changing claims remain unresolved in this adapter.
See [the complete capability map](CAPABILITIES.md),
[case contract](NATIVE_QUALIFICATION.md), and [review format](PORTABLE_REVIEW.md).
## Current-source dependency qualification

The tagged wheel above stays at v0.2.0. Declared calibration snapshots, partial
checks and pinned portable continuation require the current source checkout:

```sh
uv sync --frozen
uv run --frozen nisayon-qualify --help
```

Follow the [executable calibration and continuation example](../examples/qualification/executable_checks/README.md).
It includes expected refusal and rejection paths, permitted export and actual new
confirmation. [Capability boundaries](CAPABILITIES.md) distinguish these software
checks from native robot experiments and deployment acceptance.

The [browser instrument](../apps/instrument/README.md) has its own locked Node
environment and local file review. Neither installation starts a robot, a paid
job or a persistent service.

## Read an exported check packet (current source)

Use the archive's actual expected digest and the exact checker that produced it.
These commands execute no owner handler. The measurement selectors name the
archived model's actual scoring input and checks; they are not universal defaults.

```sh
uv run --frozen nisayon-qualify summarize-check-bundle checks.zip --sha256 EXPECTED_DIGEST
uv run --frozen nisayon-qualify explain-check-bundle checks.zip --sha256 EXPECTED_DIGEST
uv run --frozen nisayon-qualify review-check-measurements checks.zip --sha256 EXPECTED_DIGEST \
  --contract-input scoring --observation-check observe --assessment-check score
```

Read the [summary](CHECK_SUMMARY.md), [explanation](CHECK_EXPLANATION.md) and
[measurement](CHECK_MEASUREMENTS.md) contracts for exit codes and scope. A
completed process is not acceptance. Historical archives retain their recorded
checker; changing the installed source does not migrate them.

## Run the complete workflow (current source)

Use a current source checkout and a new owner directory. Install the locked
environment and generate its matching example before running the workflow:

```sh
uv sync --frozen
uv run --frozen nisayon-qualify example source-owner-project
```

The complete workflow is:

```sh
uv run --frozen nisayon qualify source-owner-project/case.json \
  --project source-owner-project --out qualification-001
```

This command executes trusted owner code. It freezes the plan, runs the existing
native checks, assesses the result and exports and rechecks
`qualification-001/review.nisayon.zip`. `result.json` names each artifact and
reports scoped software acceptance separately from unresolved deployment
acceptance. `nisayon-qualify qualify` exposes the same operation. These additions
are available from this checkout; the tagged v0.2.0 wheel retains the separate
commands in the earlier release walkthrough. Use `uv sync --frozen` here to install the current source.

The current source SDK also exposes [executable dependency checks and measured claims](../examples/qualification/executable_checks/README.md).
The OpenPI and retained Newton examples show observation reuse, fresh checks,
explicit measurement coverage and read-only reconstruction. These APIs are
available from current source; the tagged v0.2.0 wheel does not contain them.

An output directory must be new. Partial and failed runs remain retained;
retries require a new directory. `--timeout` bounds each native call and
`--total-seconds` bounds the runner, including its preflight. Neither bounds the
entire planning, sealing and review workflow. Workflow, runner and attempt
timers overlap; human effort and complete cost remain unknown. Portable replay
does not supply an independent adjudicator or confer deployment authorization.

## Compose reuse and confirmation (current source)

The engine can freeze two stages together. Create `source-owner-project/confirmation.json`
explicitly when using the default example. Only the optional `--clamp` demonstration includes them. Supply a second `CaseSpec`
with the same question, targets, declared files, premises and comparison rule,
but distinct inputs and their justified expected outputs. The case and probe
IDs may differ. The engine refuses a relaxed confirmation criterion or input
overlap, including equal integer/float representations and signed zeros.

```sh
uv run --frozen nisayon qualify source-owner-project/case.json \
  --confirmation source-owner-project/confirmation.json \
  --condition-store qualification-conditions \
  --project source-owner-project --out change-001
uv run --frozen nisayon-qualify review-change change-001
```

This executes the explicit trusted owner functions. Both plans are frozen before
either stage starts. Valid investigation acceptance permits confirmation to run;
acceptance requires both stages. A valid failure rejects. Invalid controls,
missing premises, missing outcomes or changed identities leave the result
unresolved. The unchanged single-case command still has its narrower scope.

For a subsequent run, `--previous change-001/investigation` offers retained
investigation evidence for rechecking. Only an unchanged, valid scoped claim is
reused. Otherwise the investigation runs again, with an applicability explanation.
Confirmation always requires new execution and new conditions. This conservative
workflow does not yet execute the finer dependency planner or rescore old
observations under a changed criterion.

Share and retain the explicit condition store for the entire workload. Inputs
are consumed before execution, including interrupted and unused assignments.
Renaming cases or changing the candidate does not reset consumption. The store
cannot discover exposure in another store, undeclared experiments or an external
population. Local non-reuse is neither blinding nor independent confirmation.
The SDK therefore retains unresolved deployment authority and unobserved
independent adjudication even when the declared software relation is accepted.

`protocol.json`, `reservations.json`, `receipt.json` and the referenced stage
`.nisayon.zip` files form the portable record. Copy them together to review on
another machine; raw run directories and owner code are not required.
`review-change` verifies bindings and recomputes the decision instead of trusting
`result.json`. Use the matching current-source CLI for these stage bundles. Their import into
the published browser is unqualified; the instrument does not render the
aggregate change receipt.

`--total-seconds` applies to **each** native stage (at most two). Planning, sealing
and review are additional work. Historical reused attempts are counted separately
from new execution; they are not a measured saving in complete engineering cost.
These additions require the current source checkout; they are not in the tagged
v0.2.0 wheel.
