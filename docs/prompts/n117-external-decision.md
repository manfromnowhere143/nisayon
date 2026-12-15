# N117 · Can a new measurement change one real decision?

**Proposed mission after N116 and the paired power review, 15 December 2026.**
Determine whether one permitted, independently measured change lets an
engineer make or revise a consequential task decision. First choice is
placement after a documented correction. Check the original requirement
through reset, recovery, the next placement and its required hold. A
single new record can supply a counterexample or show that a proposed
comparison is feasible. It cannot qualify a deployment on its own.

## Start with the actual branch

Read [AGENTS.md](../../AGENTS.md), [the handoff](../SESSION_HANDOFF.md),
[voice](../VOICE.md), [memory index](../../memory/INDEX.md) and
[development guide](../DEVELOPMENT.md). Verify the Git root and remote.
Preserve existing edits. Use the checkout's own CLI and a separate
worktree if another session owns the files. In a prepared environment run

```sh
git status --short --branch
git rev-parse HEAD HEAD:src/nisayon
git log -5 --oneline
nisayon start
nisayon start --focus 'paired reset identity external placement clock complete cost'
```

A fresh public clone can use `uv sync --frozen --no-editable --python 3.12`
and `.venv/bin/nisayon`. Do not synchronize an existing experiment
environment. Inspect [current evidence](../STATE_OF_NISAYON.md) and later
commits. The public [N116 record](https://github.com/manfromnowhere143/nisayon/commit/6ba4be07cf82e4b80f2f1a98e570453d896f07d6),
[power calculation](https://github.com/manfromnowhere143/nisayon/commit/5584346a2b991b7a8ba7bbe0b4d6c645145e7781)
and [illustrated review](https://github.com/manfromnowhere143/nisayon/commit/6cda52be686754e438fb9e4e86d02e7c91c82717)
are reference points. Keep later valid work. Source 0.3.0rc8 and the
hosted v0.2.0 prerelease have different scopes.

## First decision, at most four engineering hours

1. Check for a **new** authorized record. Start with the [unsent request](../reviews/decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner).
   Identify the owner, permitted use and prior exposure. Inspect metadata
   and the smallest relevant record from at most one new source. Stop on
   the first essential omission or the four-hour limit. The [20-position
   UR5 table](../reviews/decision-2026-12-15/INTAKE.md) covers the uncorrected
   robot. The [aggregate workbook](../reviews/coverage-2026-12-15/README.md#the-new-external-evidence)
   supplies no matched corrected endpoint. No new source means retain the
   missing input and stop intake. Do not repeat the earlier dataset search.
2. Record the before and actually applied revisions, paired IDs, fixture
   frame, units, calibration, raw reference, error budget, tolerance, prior
   operations, reset and observation horizon. Separate proposed, accepted
   and physical states. A version switch cannot certify physical rollback.
   Freeze admissible histories, exposure, thresholds, missingness handling,
   decision rule and stopping conditions before opening unseen outcomes.
3. Reuse [external assessment](../../src/nisayon/evaluation/external.py),
   [applicability and receipts](../EVIDENCE_APPLICABILITY.md), `CheckContext`
   and the installed bundle reader. Add a minimal source mapping only
   for observed bytes with documented semantics. Do not import [RoboLab
   assumptions](../evaluation/EXTERNAL_RECORD_ROBOLAB.md) into a different
   record. Check original assignments, raw rows and final coverage against
   a direct native scan. A digest binds bytes. Check independence of the
   measurement separately.
4. For a maximum error tolerance T, enclose the worst required error over
   the entire observed operation for each admissible history. With valid
   complete coverage and an inclusive upper limit, support the obligation
   if every such error is ≤ T. Reject if every history violates it. If the
   verdicts differ, retain two opposing histories and identify the reading
   that distinguishes them. Loose outer bounds alone may also require a
   hold. An empty compatible set is invalid. Missing essential evidence
   leaves the decision unresolved. Use the owner's actual predicate.
5. If evidence is unreliable, fix the evaluator first. Retain the smallest
   failing input, root cause, affected historical results and a test that
   fails before and passes after. Preserve historical readers and failures.
   A software-only defect can justify a scoped fix. Declare that scope
   before running it. No new selector is justified by a missing observation.

## Choose the method for the case

Follow the [engineering standard](../engineering/FRONTIER_2026-12-03.md),
[25 decisions](../engineering/decision-register-2026-12-03.json) and
[source ledger](../engineering/sources-2026-12-03.json). For a substantive
decision check original papers, official implementations and independent
tests through the applicable cutoff. Record the version and which
comparator or measurement this changes. Document the fallback and its
limits. Keep the component inventory current. The register remains
incomplete. Use the rows relevant to the one case selected.

| Work and register entries | First comparison and reason to stop |
|---|---|
| Physical sources, acquisition and clocks · S01–S05 | Use [offline interfaces](../engineering/PHYSICAL_INTERFACES.md). Separate intended commands, receipts, controller reports and independently measured applied drive. Fit one common clock to calibrated markers with drift, latency, quantization, sample aperture and gaps. Compare exact feasible histories with direct enumeration. Hold if opposing histories fit. A current reading needs a validated effort model. |
| Camera, tracker and pose · S06–S07 | Check frame registration and independent dimensions against [calibration evidence](../engineering/CAMERA_CALIBRATION.md) and [repeatability](../engineering/MEASUREMENT_REPEATABILITY.md). Compare bounded pose or displacement with the task tolerance. Shared calibration bias, image-fit error or a better mean cannot establish metric conformance. |
| Pads, contact, slip and causal effects · S08–S13 | For a permitted [Braude record](../engineering/BRAUDE_PILOT.md), first distinguish the pad effect from same-pad variation, sham reinstallation, wear and restoration. Record object, mounting, order, reset and carryover. Use direct measurements before fitting a model. A simulation or solver success cannot establish physical contact. |
| Selection, uncertainty, reuse and drift · S14–S20 | Separate the fixed panel, the future rate and the live task. Compare full adjudication, exact forced stopping and a dependency selector given the same graph. Include periodic, fixed-event or active-factor methods when relevant at matched budgets. Check matched noise preserves the marginals before data collection. Keep scoring separate from acquisition. After changed actions recompute downstream state. |
| Reproducibility, numerics, provenance, architecture and local cost · S21–S25 | Use the installed package, locked dependencies and original inputs. Check numerical decisions at the boundary with an independent calculation. Compare cold and repeated work, failed attempts and restart recovery. Keep native model, controller, Ricci, browser and hardware evidence in [their own scopes](../STATE_OF_NISAYON.md). Preserve the simplest method that meets the decision requirement. |

## Keep the experiments separate

- **Finite task.** The [sender](../experiments/results/lift-sender-2026-12-14/README.md)
  saved 67 sends and failed at 31/32. Equal-quota violations were 10
  fixed, 12 periodic and 15 robust. Those runs are consumed. Keep the
  [fresh confirmation rule](../evaluation/CONFIRMATION_OBLIGATION.md),
  including 32 new pairs wherever required.
- **Fixed panel.** [N115](../reviews/verification-2026-12-15/README.md)
  used 120 shared blocks. Exact early stopping matched all 102 assignments
  using 9,843 checks. Guarded reuse took 12,156. Adding rate inference left
  78 unresolved. Incorrect declarations caused eight false approvals in each
  routing proxy. The combined claim was withdrawn in all seven classes.
  G3 failed. G4 and G5 are open. Keep the reserve and challenge closed.
- **Future resets.** [N116](../reviews/paired-2026-12-15/protocol.json)
  tested a simulated 90% target and three five-point margins. The single
  joint approval requires every component. Positive size ≤5% per component
  suffices for that joint claim. Each of four veto routes has 1.25%.
  Per-null 95% upper limits must be ≤5.5% for decision errors and ≤1.1%
  for alarms with an analytical 1% family alarm budget. Require ≥80%
  correct and ≤20% unresolved on **each** interior model. Every procedure
  missed at least one quality requirement. These are research gates.
- **Before any new test**, verify independent sampling units, session
  dependence and the joint law. A successful hold implies a successful
  finish in the original Lift scorer. Repeated frames or relabelled
  resets cannot count as fresh pairs. Alarm-driven holds count against
  coverage and consume cost. Duplicating each reset four times allowed
  30,684 early false approvals before an eventual alarm on 100,000
  invalid paths. A variance inflation factor cannot validate an IID test.
- **What could change the conclusion.** At 12% and 18% disagreement,
  [full-record upper bounds](../reviews/paired-limits-2026-12-15/README.md)
  rule out 80% acceptance at 300 pairs for the specified independent models.
  Another stopping schedule with identical information cannot solve that
  problem. A justified additional measurement, a different evidenced
  joint law or a prospective budget could change it. The post hoc 750-pair
  example clears the hardest analytical threshold by only 0.0127 percentage
  points. It has no deployment, cost or prospective qualification. Do not
  retune the existing protocol. A new study requires a separate freeze.

## Decide whether the work is worth doing

Use [OWNER_COMPARISON](../OWNER_COMPARISON.md) unchanged. Before building
an optimization run [the cost screen](../COST_TARGET.md#screen-the-opportunity-before-building--1-november-2026).
For baseline cost C, maximum removable work R and minimum added work H, a
twofold gain needs R ≥ C/2 + H. [Current owner costs](../reviews/decision-2026-12-15/headroom.json)
are unknown. Record intake, development, setup, capture, reset, failed
attempts, retries, analysis, confirmation, review, integration and
maintenance. Keep labor, compute, elapsed time and money separate.

Freeze the candidate, populations, information, arm budgets, tests,
measurement and stopping rules before new reference outcomes. Give equal
tools, model access, instructions and deliverables to native tools plus
a capable agent, that workflow plus experiment management, frozen Nisayon,
and one justified change. A reduced comparison is a proxy. Use exhaustive
adjudication for finite truth and the competent workflow for economics.
Include useful, harmful and unresolved cases. Report errors, retained
success, new capability, coverage and holds separately.

Require matched quality without extra holds and complete cost per correct
decision ≤0.50 of the best qualified comparator. At ≥0.90 withdraw the
savings claim for the class. No aggregate can hide a missed gate.
Keep the qualified sequential comparator, seeded benchmark and [two outside
reviews](../reviews/verification-2026-12-15/REVIEW.md) open. The reserve
does not reopen because another calculation finished. Freeze the procedure
after the first supported case, then test a separately chosen untouched
incident and charge every adaptation and request for help.

## Verify and leave a record

For a frozen public source checkout with the base dependencies installed,
check the existing intake and cost readers with

```sh
.venv/bin/python -m nisayon.evaluation external docs/reviews/decision-2026-12-15/inventory.json --json
.venv/bin/python -I -m pytest -ra tests/evaluation/test_evaluation_external.py tests/engine/test_cost_opportunity.py tests/engine/test_cost_target.py
python3 docs/reviews/progress-2026-12-15/figures.py --check
.venv/bin/python scripts/check_docs.py
PYTHONPATH=src .venv/bin/python scripts/check_engineering_standard.py
```

Expect one measurable consistency check, ten absent and three inapplicable
obligations, and `repair_comparison_applicable=false` for the existing UR5
inventory. The historic [assessment](../reviews/decision-2026-12-15/assessment.json)
predates the [coverage wording change](https://github.com/manfromnowhere143/nisayon/commit/612c19b3daf37ab5cd885735e29978120982fcdc).
Compare fields and classifications, retaining both texts. Use the
[full research replays](../../README.md#replay-the-fixed-panel-and-paired-tests)
only for relevant changes or verification. A clean replay adds no trials.

Return the exact source, new evidence, changed or withheld decision,
witness, baseline, ledger, failures, commands, checks, skips and next
missing observation. Record a sourced memory note, checkpoint and short
handoff. Verify any combined changes on both histories. Preserve human
authorship, separate private work from public source and verify the remote
tree after publication. Keep hosted CI manual. No outreach, spending,
hardware operation, package upload, hosted tags or website deployment is
authorized by this brief.
