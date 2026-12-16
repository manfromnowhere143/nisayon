# Review a change and its evidence

Start with a small native software decision. The example runs actual Python
functions, records their calls, checks the declared relation and exports a
packet that can be reviewed without the owner's source. It requires no account,
model download, simulator or hardware.

## Start with an unfamiliar packet

Run `nisayon review FILE --identify` from the [source installation](QUICKSTART.md).
Look for the reader, scope, companion files and checkpoint requirement.
Use the digest supplied separately by the sender for reassessment.
A successful review of a study can reproduce a rejection. Inspect the
study result before interpreting the exit code. To see that distinction
in software, [run the clamp example](QUICKSTART.md#run-a-change-that-fails-confirmation).

## Check a claim of reuse

Start with [the 120 matched resets](reviews/progress-2026-12-15/README.md#paired-lifts)
and count the losses left outside the probe. Compare the cache with the
[exact early stop](reviews/verification-2026-12-15/README.md#which-experiments-changed-the-decision)
on all declaration variants. The [paired inference study](reviews/paired-2026-12-15/README.md)
asks a different question about future resets. Check the sampling unit,
the probability model and any late monitor veto before interpreting its
[reproduction results](../README.md#replay-the-fixed-panel-and-paired-tests).
The [power calculation](reviews/paired-limits-2026-12-15/README.md)
limits what a new rule can achieve from the same observations.

## Test a rule on the next lifts

Run the [three-packet check](experiments/results/lift-sender-2026-12-14/README.md#review)
with source candidate 0.3.0rc4. It rederives both fitted rules from
A before checking B. Compare `original.robust` with the full sender, then
`quota.robust` with `quota.grid` under the same cap. The two `conflicts` give exact
readings where incompatible actions first become possible.

## Test one setting across three resets

From the current root, run
`uv run --frozen python -m examples.qualification.lift_threshold.check`.
For a shorter review, use the [installed conflict reader](../examples/qualification/lift_threshold/README.md).
It checks why a setting for each pair does not yield one setting for
all three. The full comparison also checks costs, assignments and the
[failed 32-reset transfer](experiments/results/lift-threshold-2026-12-14/README.md).

## Check a decision with an uncertain observation

The [observation example](experiments/results/lift-threshold-2026-12-14/ORDER.md) uses
a single packet. Check the setting selected at a reading of 0.2
with error 0.04, then try the exact midpoint at which no setting can
satisfy all compatible resets. The short route verifies 71 direct
simulations without the search.

## Decide what the recorded drive can establish

The [installed example](../examples/qualification/g1_observation/README.md)
includes the same coarse record for two opposed outcomes, an ordered
capture, a single distinguishing sample, a contradiction, partial
drive and missing observations. The reviewer reconstructs every
decision using the packet and a separately retained digest. Use
the [source comparison](experiments/results/g1-observation-2026-12-14/README.md)
to check the origin and applicability of the task labels.

## Check when a sender could try again

Run `uv run --frozen python -m examples.qualification.actuator_receipt.review`.
The [receiver example](../examples/qualification/actuator_receipt/README.md)
checks five archives without the native code. In `natural`, compare
eight completed tasks with three late validations. In `workload`,
compare the 180 g history at 314 and 532 intervals. In `boundary`,
only two of four timing interventions reach the full 800. Inspect the
[control at release 531](experiments/results/actuator-receipt-2026-12-14/README.md#the-recovery-window).
The optional `comparison` command checks the installed pair separately
and tests the clock premise on the original records.

Use `uv run --frozen python -m examples.qualification.actuator_receipt.review --outage`
for the [blocked proposal](experiments/results/actuator-receipt-2026-12-14/OUTAGE.md).
Compare `serial` with `serial_seen`. The receiver prepared one fallback
in time but the caller learned about it too late. The task stayed
unresolved in both the source run and the installed repeat.

## Check which drive reached the simulated joints

Run `uv run --frozen python -m examples.qualification.g1_latch.review`.
Compare trials 15 through 18 in `retry` with the four installed repeats
and the eight neighboring controls. In `resolution`, each row starts
with an intact control. The first pair still disagrees at both finer
steps. The [review route](../examples/qualification/g1_latch/README.md)
also shows what happens if a single loss reading is inverted.

## Check a missed command

Run `uv run --frozen python -m examples.qualification.command_delivery.review`
from current source. Expect 158 trials, no winner and no new confirmation.
With `--full`, check `clocks` for all seven measured overruns, `pending`
for the seven matched interventions and `observation` for the failed
prediction at 378. In `landing` check the two different confirmation
ticks and the two measured overruns at 175. The [review route](../examples/qualification/command_delivery/README.md)
uses the base wheel and example reader files. [Archived job times](experiments/results/command-delivery-2026-12-14/README.md)
and native simulator measurements remain trusted inputs.
The [installed check](experiments/results/command-delivery-2026-12-14/INSTALL.md#compare-all-sixteen-histories)
compares 16 further executions. Expect one change in whether the
measured update fit its budget. Use `--installed` for that comparison.
Use `--inertial --full` for [48 separate simulations](experiments/results/command-delivery-2026-12-14/AUDIT.md).
Only the timestamp control at 175 failed the task. The shifted controls
at 174 and 176 finished. Check the host overruns in all four arms.

## Check a recovery at landing

In the [nine measured simulations](reviews/progress-2026-12-15/README.md#when-did-the-correction-reach-the-joints),
compare records 03 and 04 against 05 on the same reset. The two
requests differed by 334 jobs. Both changed the target at job 366
and reached the simulated joints at 367. Verify that the motion
then matched through inspection. Records 06–08 used the original
solver. All three stopped on timing losses.

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_warning.report
```

The [reader](../experiments/ricci_warning/REPRODUCE.md) checks the
saved records. The separate native replay regenerates the changed
histories. A recovery on the experimental solver alone leaves the
comparison against the retained controller open.

## Check fallback readiness separately from completion

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_service N122 8 --sensors attested --tick 557
PYTHONPATH=src .venv/bin/python -m experiments.ricci_service N126 0 --compare 1
PYTHONPATH=src .venv/bin/python -m experiments.ricci_service.verify
```

The first task finished even though the driver woke past the edge.
The second comparison should first differ in selection at 325, drive
at 326 and sensing at 327. Check [all 99 records](../experiments/ricci_service/README.md)
and the [separate native reconstruction](../experiments/ricci_service/REPRODUCE.md).
A later simulation latch cannot establish a timely physical command.

## What if the driver has yet to read the sample?

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_receiver --trial 15 --tick 325
PYTHONPATH=src .venv/bin/python -m experiments.ricci_receiver --trial 17 --tick 325
PYTHONPATH=src .venv/bin/python -m experiments.ricci_receiver
```

Both simulations finished. Compare the publication time of the backup,
the qualified command at 20 ms and the next simulated input. In trial 15
the simulator waited. Trial 17 could use the sample directly. Check the
[early stops](../experiments/ricci_receiver/README.md) before interpreting
the pair. [Rebuild all histories](../experiments/ricci_receiver/REPRODUCE.md)
in the original native environment.

## Inspect the sample behind a late command

[Compare jobs 489 and 490](../experiments/ricci_schedule/REPRODUCE.md).
Check the next queue append, retrieval and publication against 40 ms
from the first release. The [paired table](../experiments/ricci_schedule/MEASUREMENTS.md)
uses the actual treatment order. The frozen calculation subtracted
trials in chronological order even when the reference ran second.
[Check both readings](../experiments/ricci_schedule/README.md)
and the missed exposure before interpreting any gain.

## Review a contact change and the next operation

Run `uv run --frozen python -m examples.qualification.contact_transition.review`.
The [G1 study](experiments/results/contact-transition-2026-12-14/README.md) checks a changed contact
and controller, a failed larger lift and an unresolved final confirmation.
The accepted recipe cannot establish where the last trial ended.
The base reader needs no simulator. Add `--full` for 227 returned
trajectories including stopped prefixes, a lost start, matched scripts,
the station error bounds and numerical checks. A successful review means
the record recomputed. [Run the native example](../examples/qualification/contact_transition/README.md#run-the-native-path)
with its own locked CPU dependencies.

## Inspect a succession of changes

With the same locked source setup, run
`uv run --frozen python examples/qualification/succession/review.py`.
This reads the [pinned study](experiments/results/succession-2026-12-13/README.md)
using the portable evaluator and a second calculation of the trajectory
requirements. It requires no simulator. The report includes rejected and
unresolved proposals. Exit zero means the retained decisions recomputed
successfully. [Run a new campaign](../examples/qualification/succession/README.md)
with the separate CPU profile.

Read `live.verdicts` in order. The baseline and the first two changes pass.
Two proposals fail and a missing measurement leaves the next unresolved.
The last entry confirms change 2 again. The run assigned 63 trials and
recorded 64 attempts, including one interrupted trial. The
[installed reader check](experiments/results/succession-2026-12-13/verification/portable.json)
also refused a different checkpoint.

For the [writer comparison](experiments/results/verified-prefix-2026-12-14/README.md),
run `uv run --frozen python examples/qualification/succession/review_prefix.py`.
It checks 18 retained archives against the original fixed measurements.
Look for `attempts` of 1,134 and `missing` of 18. The timing criterion
uses the recorded counters and clocks. Only another execution can measure
your machine. [Cross the two checkpoints](experiments/results/verified-prefix-2026-12-14/README.md#two-valid-endings)
to see why the accepted parent alone is insufficient.

Two further checks answer different questions. The
[command replay](../examples/qualification/succession/README.md#recompute-the-saved-study)
compares recorded outputs with a new solve of the declared model. The
[panel analysis](experiments/results/succession-2026-12-13/PANELS.md#reproduce)
checks the choice of conditions on exposed resets. Neither changes the
original verdicts.

## Current-source proof

Use Python 3.12.13 and uv 0.11.28 in a clean checkout of the revision under review.
The installer and reader must come from that same revision:

```sh
uv sync --frozen
make reviewer-proof
```

The command exits zero only when all four observations agree with their expected
outcomes. The underlying CLI distinguishes them:

| Observation | Expected decision | CLI exit |
| --- | --- | --- |
| Correct normalization on two exposed inputs | Software `adopt` | 0 |
| Candidate with the wrong sign | Software `reject` | 1 |
| Required seal removed from a copied store | Software `unresolved` | 3 |
| Export reviewed after the owner directory moves | Software `adopt` | 0 |

Deployment stays `unresolved` in every case. Invalid input is a separate CLI error,
exit 2. The proof wrapper's zero exit means those checks behaved as declared; it
does not turn the negative case into a successful candidate.

To retain every command, output, exit status, timing and archive digest, choose a
new output directory:

```sh
uv run --frozen python scripts/reviewer_proof.py --out /tmp/nisayon-review-new
```

The first local run took 5.70 seconds on macOS 14.4 / Apple Silicon and exported
101,288 bytes. Setup is excluded. This is one observed duration, not a performance
guarantee. Without `--out`, temporary results are removed after checking.

For an installation from the published wheel, use the immutable
[v0.2.0 quickstart](https://github.com/manfromnowhere143/nisayon/blob/v0.2.0/docs/QUICKSTART.md).
The current source candidate is 0.3.0rc11. Keep the source commit and
wheel digest with the version string. Use the CLI reader from the
producing revision for this proof. Browser compatibility is separate.

## Read the decision

The current-source commands `nisayon qualify` and `nisayon-qualify qualify`
share one qualification workflow. An invocation error leaves the candidate
unjudged. A completed rejection means a valid comparison failed its stated
requirement. Keep unresolved evidence separate from both.

```mermaid
---
config:
  flowchart:
    nodeSpacing: 22
    rankSpacing: 30
    padding: 9
---
flowchart TB
    accTitle: Qualification command outcomes
    accDescr: An invalid declaration exits 2 without execution. Otherwise the SDK runs the checks and reviews their evidence. Insufficient evidence exits 3. Valid evidence leads to rejection at exit 1 or scoped adoption at exit 0. None authorizes deployment.
    C["nisayon qualify<br/>nisayon-qualify qualify"]:::entry --> V{"Valid<br/>input?"}:::test
    V -->|No| X["2 · Input error"]:::gate
    V -->|Yes| S["SDK checks<br/>and review"]:::entry
    S --> Q{"Enough<br/>evidence?"}:::test
    Q -->|Yes| T{"Requirement<br/>met?"}:::test
    Q -->|No| U["3 · Unresolved"]:::gate
    T -->|No| R["1 · Reject"]:::reject
    T -->|Yes| A["0 · Adopt<br/>in scope"]:::adopt
    classDef entry fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef test fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#945909,color:#533600,stroke-width:1.5px
    classDef reject fill:#fff0ed,stroke:#a0483a,color:#61271e,stroke-width:1.5px
    classDef adopt fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
```

The [wheel verification procedure](reviews/sdk-cli-publication-2026-12-13/README.md)
exercises these outcomes through installed commands. The Python SDK returns
assessments or raises exceptions. It does not assign process exits. These
exit meanings apply to qualification. A transport or record verification
command can succeed while its packet contains a rejection.

## Inspect the scientific result separately

The [combined-change example](../examples/qualification/compound_change/README.md)
provides a second offline route: run six assigned cases, then review pinned
records without executing the producer. It retains the harmful interaction,
missing observations, uncertain history and intervals that cross the limit.
Its three workflows agree; the [finite proof](experiments/results/compound-decision-proof-2026-12-13/README.md)
explains why accepted individual changes and even an identified model can leave
the combined decision unresolved. Neither example supplies a physical result.

The [B2 learned-policy experiment](experiments/results/b2-semantic-transfer-001/README.md)
retains 9/10 corrected and 0/10 unchanged task completions on its fresh paired
simulator conditions. It establishes that scoped intervention result. It does
not establish hardware transfer or cumulative learning.

The [EDPI finite study](../experiments/edpi_finite/README.md) found no acquisition
advantage; the [symmetry argument](../experiments/edpi_finite/SYMMETRY.md) explains
why the compared choices tie. [Numerics04](../experiments/ricci_numerics04/README.md)
preserves controller regressions even though one numerical solver passes the
captured numerical screen. These failures determine the next work.

The [current research decision](RESEARCH_PLAN.md) retains the
[camera-change roadmap](engineering/ROADMAP_2026-12-05.md) and specifies the
[missing placement](reviews/decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner).
Owner-defined acceptance, independent measurement,
fresh confirmation and complete-cost comparison remain open. The
[EDPI research plan](EDPI_RESEARCH.md) separates evidence applicability,
experimental economy, cumulative adaptation and physical transformation.
Cumulative progress needs old, new and compositional tasks evaluated across
successive changes under matched budgets; preserving evidence files alone does
not establish retained competence. No new campaign is claimed by this proof.

The [merged Retriever correction](https://github.com/openretriever/retriever/pull/29)
is separate evidence of externally reviewed engineering work. It is neither a
Nisayon hardware result nor acceptance of the broader research claims.

## Development checks

`make check` runs the base checks. `make check-native` installs a separate locked
environment and requires native qualification and contact execution. The
[development guide](DEVELOPMENT.md) records intentional optional skips and the
browser checks. Hosted workflows remain manual-only; a local pass does not imply
a hosted Linux or macOS result.
