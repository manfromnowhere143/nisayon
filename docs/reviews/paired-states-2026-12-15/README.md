# N117 · Would a corrected placement change the decision?

**The physical decision is still open.** The permitted [UR5 table](../decision-2026-12-15/EXTERNAL.md)
contains uncorrected positions. The [companion workbook](../coverage-2026-12-15/README.md#the-new-external-evidence)
reports aggregate metrics. I found no newly authorized placement matched to
a target and the correction actually applied. The original upstream revision
remained `cbfbcb35`. I stopped intake at that omission without opening more
datasets. The request is unsent. No owner has been enrolled.

The [next measurement](HOLD.md) depends on what would change an engineer's
decision. First record the proposed action without the new observation and
the rule for revising it. Then identify whether the tolerance covers an
endpoint, prescribed samples or the entire hold through the next operation.
For the last case, accurate endpoints can hide an excursion. I give two
opposing trajectories and an exact test of whether even one more perfectly
accurate reading could establish conformance under an explicit motion bound.
The examples are constructed. There is no owner threshold or measured rate.

## The software decision that changed

In a paired experiment, two runs can have the same condition label, valid
state digests and complete traces, yet start in different states. This
can confound the effect of the change. [The design](DESIGN.md) and
[comparison](compare.py) concern only the exposed Lift v3 simulation.

The smallest failing edit replaces the last input digest of run 68
(`trace[38].state_before_sha256`, beginning `1463f7d25cf7bf`) with a
different well-formed digest from run 5 (`9878d824c44e03`). No counts or
outcomes change. The 0.3.0rc8 inventory carries the same evidence for
both documents. Only its inspection time can differ. A second control
changes the candidate's reset **and** its first input together. The
trace now agrees with its own reset. Only checking the assigned reference
reveals the difference inside this bundle.

The earlier intake checked presence and membership. [The full evaluator](../../../src/nisayon/evaluation/confirmation.py)
already compared paired starts. [The native adapter](../../../src/nisayon/evaluation/first_case.py)
already checked the state entering each step. Source [0.3.0rc9](https://github.com/manfromnowhere143/nisayon/commit/e3fca56fb4ecdcd78e58ed9469250da3f18fcf78)
now performs these necessary checks during intake. It follows explicit
assignments by ID and legacy lists by position, including reproduction.
It compares state digests. Separate runs can have distinct reset
identifiers. Equality does not prove independent sampling.

| Structural screen on the same 12 documents | Intact eligible | Damaged eligible | Median elapsed for 12 |
|---|---:|---:|---:|
| [0.3.0rc8](before.json) | 2/2 | 10/10 | 176.41 ms |
| [0.3.0rc9](after.json) | 2/2 | 0/10 | 206.40 ms |
| Direct state comparison alongside rc9 | 2/2 | 0/10 | 24.40 ms |

Of the ten damaged controls, eight contain contradictions. Two only
lack a usable input digest. The screen rejects the first eight and
withholds eligibility on the other two. It keeps a missing observation
and a later contradiction together. The full evaluator with the
original store invalidates all ten, because it can compare even the
missing values with the actual trace. Both software versions recover
the original acceptance and the reordered control. The pre-existing
[13 coverage controls](../coverage-2026-12-15/README.md) keep their prior
screen decisions. No historical verdict changed in these comparisons.

**A remaining limit.** In the separate thirteenth case I changed an
intermediate output and the following input to the same value. Both
internal screens still allowed review. Only the original execution
record exposed the edit, with `raw_trace_mismatch`. Preserve that source.
A saved inventory from before the new check needs a fresh scan of the
original document. `state_links_unchecked` identifies that gap.
The check identifier in a new inventory records a claim. It cannot
authenticate a submitted summary.

## Comparison and cost

[Declarative checks](https://www.vldb.org/pvldb/vol11/p1781-schelter.pdf)
can test completeness. [Deequ's synchronization comparison](https://github.com/awslabs/deequ/blob/fe256f5a71d1bb303226cbc07105b66681a17f5b/src/main/scala/com/amazon/deequ/comparison/DataSynchronization.scala)
also compares columns after a keyed join. Here the 69 runs and 3,812
recorded steps already fit in memory. The direct comparator joins the
pairs by run ID and compares whole lists of inputs and preceding outputs.
Use it for these specific equalities. The installed scan also checks
observation coverage, assignments and other obligations and reports
witnesses in its existing traversal. There is no speed advantage here.
No distributed framework was timed.

Four repetitions alternate order on each decoded document. Reported
medians exclude parsing, the thirteenth control, and full adjudication.
On an M1 Pro with Python 3.12.13, both complete commands including
parsing, control construction and the original store took 125.03 and
127.63 seconds. Other work ran concurrently. Peak resident sizes were
446,627,840 and 425,230,336 bytes. The totals include the inner comparisons.
The original [cost screen](../decision-2026-12-15/headroom.json)
reproduces unchanged. Intake, setup, changes, retries, confirmation,
review, adoption and maintenance lack a matched owner ledger.
[Owner value and reuse](../../OWNER_COMPARISON.md) remain unresolved.
There is no new capture, hardware run, reserve opening or spending decision.

## Reproduce

Use a fresh checkout and the installed package. The optional raw replay
requires the original Lift v3 execution directory with the pinned manifest.
Without it, omit the second path. The script then compares structural
screens only. The archived results include the full decisions.

```sh
uv sync --frozen --no-editable --python 3.12
R=docs/reviews/paired-states-2026-12-15
.venv/bin/python -I "$R/compare.py" "$PWD"
.venv/bin/python -I "$R/hold.py"
.venv/bin/python -I -m nisayon.evaluation external docs/reviews/decision-2026-12-15/inventory.json --json
.venv/bin/python -I -m pytest -ra tests/evaluation/test_inventory_coverage.py tests/evaluation/test_evaluation_external.py tests/engine/test_cost_opportunity.py tests/engine/test_cost_target.py
```

To recover the earlier screen use a separate installation at `7eb73098`
and the same comparison script. The [design](DESIGN.md) was fixed in
`b936259e`. The tests and script in `f22fbb0e` preceded the correction.
Seventeen new tests failed against rc8. The installed rc9 run passed
144 focused tests including one additional serialized-inventory test.
The UR5 result still has one measurable consistency check, ten absent
and three inapplicable obligations. Compared with the [historic assessment](../decision-2026-12-15/assessment.json),
only the explanatory reading and assessment timestamp differ.
`repair_comparison_applicable=false` remains the relevant output.

The wider installed run used `python -I -m pytest -ra tests/evaluation tests/engine/test_cost_opportunity.py tests/engine/test_cost_target.py`.
It passed 714 tests and recorded 15 skips with no PyTorch in the base
installation. In a separate locked simulation environment the two A1
assessment modules and the processor float32 check passed 19 tests.
One earlier skip covered an entire module. The engineering register
suite passed 25 tests. Nine install and release checks passed. These
runs overlap the focused checks. Neither the control panel nor any
test count adds an independent trial.
