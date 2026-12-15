# Which measurements support a repair comparison?

**15 December 2026.** In a retained Lift record, I deleted the last outcome
of the last run. The inventory still reported 14 measurable obligations
and offered a repair comparison. It had inspected the first step of the
first run. Two labels, candidate and condition, were enough to offer the
comparison even when the report also rejected the record.

[0.3.0rc7](../../../src/nisayon/evaluation/_inventory_coverage.py) checks each
recorded step and the declared run membership. It reports a witness for
each affected field and severity. A missing observation in one run cannot
hide a contradiction in another. A measured failure still counts as evidence.
**The full evaluator already withheld approval on all 11 damaged controls.**
This corrects intake. It changes no historical robot decision.

## The new external evidence

Can the corrected UR5 keep a placement within tolerance through recovery
and the next operation? The earlier [20 positions](../decision-2026-12-15/EXTERNAL.md)
were all uncorrected. The authors' [data note](https://github.com/pauljac7700/ASTGCN-robot-pose-deviation/blob/65c8296f92bffb48045a0c1c6a4d5b2f8297ccf1/data/README.md)
identifies the released subset and says other measurements remain at
Tsinghua University. I checked the [companion workbook](https://github.com/pauljac7700/ASTGCN-robot-pose-deviation/blob/65c8296f92bffb48045a0c1c6a4d5b2f8297ccf1/results/all_models_metrics_compared.xlsx)
under the [intake limit](DESIGN.md). Its [four tables](workbook.json) put
metrics against models. The two UR5 sheets report grids. Neither reports
a corrected observation for a known random target. I stopped after the
14,948-byte workbook. No model was selected and no source values were imported.

An aggregate error can improve while the next placement falls outside the
owner's limit. It can also improve while that placement succeeds. Both
histories remain compatible. [Woodside et al.](https://www.nist.gov/publications/evaluation-methods-assessing-robot-kinematic-model-accuracy-presence-noise)
show why isolating deterministic error from repeatability and measurement
noise matters. Neither a model score nor a tracker name resolves that uncertainty.
The [unsent request](../decision-2026-12-15/EXTERNAL.md) still stands. Supply one
permitted corrected placement matched to an earlier target, the applied
configuration, task frame and tolerance, independent reference with error
bounds, reset or recovery history and the next measured operation. Keep a
different incident untouched for reuse. No new physical decision is supported.

## What the comparison tests

The [fixed question](DESIGN.md) at `bfc22659` and the [control code](compare.py)
at `f9c3dd8d` precede the implementation at `612c19b3`. This exposed software
comparison uses one historical Lift v3 simulation, 69 runs and 3,812 rows.
Its five reproduction runs include the measured failures `regression-0` and
`suppression-0`. Its 32 later pairs belong to this old record. It supplies
no new confirmation for sender selection or any other intervention.

[Declarative quality constraints](https://www.vldb.org/pvldb/vol11/p1781-schelter.pdf)
already cover checks like completeness and uniqueness. [TensorFlow Data Validation](https://www.tensorflow.org/tfx/guide/tfdv)
also supports schema and distribution checks. Here a single missing value
can change eligibility, and both members of each pair are named. An exact
traversal is a competent baseline at this size. It needs no training,
sampling or distribution threshold. [Robot data quality](https://arxiv.org/abs/2611.22388)
and [instruction mismatch](https://arxiv.org/abs/2608.07895) studies also
identify errors a complete field table cannot rule out. No semantic model
or third-party framework was benchmarked here.

| Screen on the fixed cases | Complete retained | Damaged called ready | Median for 13 cases |
|---|---:|---:|---:|
| [0.3.0rc6](before.json) | 2/2 | 11/11 | 0.53 ms |
| Direct scan alongside rc7 | 2/2 | 0/11 | 30.43 ms |
| [0.3.0rc7](after.json) | 2/2 | 0/11 | 177.40 ms |

The original and a copy with a failed run moved to the end are the two
complete controls. The other copies lose or corrupt an observation, reset,
stamp, outcome, height, action, index, trace or run. Each arm sees the same
parsed object. Four local repetitions alternate order on Python 3.12.
Times exclude parsing and file reads, and other local work was running.
The direct check returns one bit for these faults. Nisayon checks more
fields and constructs the obligation report. The direct check is faster
and ties on the planned answers. Stop here on optimization.

### What the raw files add

On the public bundle alone, `evaluate` returns `unresolved`. It cannot
verify 212 of 215 manifest entries. With the original simulation store,
both versions recover the old acceptance. Across the 13 fixed controls,
the [reference results](adjudication.json) are two accepted, six invalid
and five unresolved. A missing final outcome leaves an assigned outcome
unknown. A missing observation can contradict the recorded trace.
No new physical or simulated execution was performed.

Two **additional, adaptive probes** illustrate the boundary. Dropping
the final row made the remaining task result disagree with the run summary.
The first implementation missed it. The corrected screen compares them
under the [Lift writer's rule](../../../src/nisayon/engine/lift.py). When I
also changed the summary to match, the screen again allowed structural
review. The full evaluator detected a raw trace mismatch in both cases.
The same limitation applies to a fabricated inventory. Counts and field
labels cannot authenticate a source or establish an unobserved horizon.
Use the frozen protocol, actual raw files and history for adjudication.

## Reproduce

From the repository root with the source environment installed, run

```sh
uv sync --frozen --python 3.12
R=docs/reviews/coverage-2026-12-15
B=docs/experiments/results/lift-v3/bundle.json.gz
.venv/bin/python -I "$R/compare.py" "$PWD"
.venv/bin/python -I -m nisayon.evaluation external "$B" --json
.venv/bin/python -I -m nisayon.evaluation evaluate "$B" --json
.venv/bin/pytest tests/evaluation/test_inventory_coverage.py tests/evaluation/test_evaluation_external.py
```

For `external`, exit 0 means assessed, including incomplete inventories.
Read `repair_comparison_applicable`, `findings` and `rejections`. Exit 1
records inconsistency, exit 2 malformed or unreadable input. `rows` refers
to the first run. `native_coverage` totals all recorded runs and steps.
Rebuild old native inventories from the original input. Only a complete,
consistent, single inventory with coverage can qualify for structural review.

If you have the original execution directory, set `RAW` to its path and run
`.venv/bin/python -I "$R/adjudicate.py" "$PWD" "$RAW"`. This checks the
manifest identity, creates temporary copies and calls the existing evaluator.
The public bundle suffices for the screen and the unresolved comparison.
Use a separate environment installed from `44f5926b` with the same scripts
to recover the earlier answers.

[Verification](checks.json) gives installed versions, compatibility and
cost scope. The [owner comparison](../../OWNER_COMPARISON.md) remains
open. Its [twofold cost ceiling](../decision-2026-12-15/headroom.json) stays
unresolved because this source adds no owner costs or bounds on removable
work. Keep all four arms at equal information and quality. There was no
enrolled engineer, independent holdout, new capture or measured owner cost. No inference about false approvals in deployment,
economic advantage or cumulative learning follows from these controls.
