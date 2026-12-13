# Which inspections can we skip after the second upgrade?

**13 December 2026 · exposed software study · keep the example.**

Both single changes pass. Together they produce 1,600 µm of modelled travel
against a 1,400 µm limit in every episode of the harmful case. Its three first
reference labels all fail. The sequential check rejects the frame even though
the separate fresh check at 1,080 µm passes. A second implementation reaches
the same conclusion. Both use 247 new labels across all 16 cases.

The more consequential result is a limit on early stopping. A requirement to
preserve the full review's decision rules out the statistical shortcut.
[Use deterministic curtailment](../../../../examples/qualification/sequential_audit/README.md#use-one-plan)
when every valid completion must agree.

## Inspect the records

Run from the repository root after `uv sync --frozen`. These commands require
no hardware, network, live owner source or producer execution after setup.

```sh
D=examples/qualification/sequential_audit
R=docs/experiments/results/sequential-audit-2026-12-13
uv run --frozen python "$D/recheck.py" "$R" --sha256 75680ffa157cde1f94a6bfb640d69bcca836b8e4e4154020124012f4326e9221
uv run --frozen nisayon-qualify summarize-check-bundle "$R/bundles/sdk_sequential/combined.zip" \
  --sha256 b3e5badb0ab258c29b8078aa0453e13741276d4af5a8c297deb871120dca0f50
uv run --frozen python "$D/verify.py" "$R/records/sdk_sequential/combined.json" \
  --plan-sha256 e6535f9b2e7792fe75d381a612036e84716e37cb5381d44d75109965b40d85eb \
  --sha256 4f18395ba9b99aad910f5b666af10f220a340003d4ed5c119476f3a95b5766c1
```

The first two commands succeed on verified records. The third returns **1**
with `review=matched` because the frame is rejected. The generic bundle summary
verifies provenance and structure. The separate study reader also recomputes
the authored observations, scope, reservations, assigned actions, first stop,
decision and comparison. The [candidate](records/sdk_sequential/combined.json)
and [reference](records/native_sequential/combined.json) have identical content.
All 16 such pairs match. [Run a new comparison](../../../../examples/qualification/sequential_audit/README.md#reproduce-the-comparison)
or inspect [the full case table](report.json), [exact path counts](risks.json),
[execution index](index.json), [source identities](freeze.json) and
[verification record](verification.json).

## Assignment and comparison

Public source base `4898201b41775978a64cd93df2ad5a08f02b67a7`.
The [protocol](../../../../examples/qualification/sequential_audit/protocol.json)
was committed as `bc0ac93dd339c1d40ba5ace66f8f3a1f6310af8e` and the
[seven draw schedules](../../../../examples/qualification/sequential_audit/orders.json)
as `85aabeebdecdbe3123d505eb6df979361b94119c`. The executable source and
tests are in `e484878b74fd8c22d9b726d590b03da9f35655dd`.
Equal frames share a schedule.
These are development controls with known case construction. There was no
sealed evaluation or independent operator. The same author supplied the
producer and the separate calculations. An independently operating agent
or owner did not participate.

Each frame contains 40 episodes marked accepted by an illustrative evaluator.
The unit is an episode, grouped under four setup IDs. At base speed 30 or
40 mm/s and 10 ms exposure the proxy is speed times exposure in µm. A doubles
speed, B doubles exposure. The protocol fixes which episodes use 40 mm/s.
The reference counts failures strictly above 1,400 µm. K ≤ 8 meets the
frame requirement. The auxiliary fresh condition has a separate speed and
threshold. Either unresolved component withholds a decision. Among complete
pairs either rejection vetoes support. Order of multiplication is immaterial.
The model says nothing about installation history, optical performance,
production tolerance or a population of future sessions.

| Method | New labels | Reused panels | Support / reject / unresolved | False support / reject | Confirmation attempts / missing | Row time |
| --- | ---: | ---: | --- | --- | --- | ---: |
| Full rerun, fixed | 561 | 0 | 6 / 4 / 6 | 0 / 0 | 16 / 1 | 0.621 s |
| Dependency check, curtailed | 320 | 4 | 6 / 4 / 6 | 0 / 0 | 16 / 1 | 0.384 s |
| SDK, fixed | 401 | 4 | 6 / 4 / 6 | 0 / 0 | 16 / 1 | 3.140 s |
| SDK, sequential | 247 | 4 | 6 / 4 / 6 | 0 / 0 | 16 / 1 | 2.841 s |
| Native, sequential | 247 | 4 | 6 / 4 / 6 | 0 / 0 | 16 / 1 | 0.313 s |

Counts are actual synthetic requests. All arms use the same assignments,
fresh checks and scope. Full rerun has 14 complete panels, one invalid first
reference and one unqualified bound. The fixed SDK arm validates its terminal
calculation with `assess_reference_sensitivity`. The dependency baseline can
also stop on forced abstention. This reduced its initial 329 calls to 320
without changing any verdict. Both sequential arms use the same rule with
different arithmetic. They receive only an ordered prefix at each look.
All implementations write JSON and request logs. This packet retains all
case records, fresh reservations and 32 portable SDK bundles. The bundles
include each new SDK request and response. Native request logs stay local.

There were zero missed mandatory checks. Each arm detected one absent sentinel.
Only 10 of 16 cases per arm reached a decision. The six unresolved cases are
missing confirmation, a shared label error, ambiguity across the limit,
unmeasured labels, invalid reference and unknown error bound. The four
reuses follow the benign case. Display units can change without affecting
the audit, a changed sentinel scorer gets a new score, and the failed and
missing fresh checks each block support. A zero in the calls column for
unknown uncertainty means that no label could justify the requested inference.

## The decision that changes

The smallest full-budget false support found has N = 8 and L = 2. In draw
order the outcomes are five successes followed by three failures. The
sequential rule supports at five. The fixed and curtailed procedures reject
after eight. With three true failures there are 56 equally likely binary
orders, and exactly one starts this way. For N ≤ 7 the largest count of
orders is 35, so no nonempty wrong tail can cost strictly less than 1/40.
Sorting the five successes first destroys the random-order guarantee.

For the main frame the following expectations average over **every** binary
order at each indicated K. These rows assume correct, complete reference labels.

| Cap | True failures | Fixed reviews | Curtailed reviews | Sequential reviews | Sequential error |
| ---: | ---: | ---: | ---: | ---: | --- |
| 40 | 0 | 40 | 32 | 13 | 0 |
| 40 | 8 | 40 | 39.758 | 37.771 | 1,909,965 / 76,904,685 false rejections |
| 40 | 9 | 40 | 36.900 | 35.147 | 6,831,426 / 273,438,880 false supports |
| 40 | 40 | 40 | 9 | 3 | 0 |
| 24 | 8 | 24 | 21.609 | 23.142 | 1,909,965 / 76,904,685 false rejections |
| 24 | 9 | 24 | 21.901 | 23.034 | 6,324,435 / 273,438,880 false supports |

At cap 24 and K = 8, unresolved probabilities are 95.80% fixed or curtailed
and 93.32% sequential. At K = 3 the sequential and fixed decisions differ
on 2,951 of 9,880 orders, including transitions to or from unresolved.
A low error rate can coexist with frequent disagreement. Curtailment agrees
with the fixed decision on every binary order for both caps and all 41 totals.

The [enumerator](../../../../examples/qualification/sequential_audit/enumerate_risks.py)
also checks 509,934 direct path comparisons through N = 10 and 327,680
adversarial views at N = 8, L = 3 with arbitrary masks and at most one
binary flip. The latter yielded zero wrong decisions under the hard bound.
The [derivation](../../../../examples/qualification/sequential_audit/README.md#decision-mathematics)
explains the conditional guarantee and its limits. No optimality claim follows.

## Complete cost and stopping decision

| Work | Observation | Remaining cost |
| --- | --- | --- |
| Intake, declaration, reference qualification | Exposed design and authored controls | Owner effort and independent reference work unknown |
| Shared setup | 0.0034 s in this run | Installation, equipment and calibration unknown |
| Acquisition, scoring, reuse, confirmation, export | Per-arm counts and row time above | No physical resets, retries or equipment charges measured |
| Review | 7.303 s to generate all rows, then 2.280 s to recheck and write the report | Human review, adjudication and adoption unknown |
| Maintenance and recovery | An interrupted request and stale records exercised in tests | Human recovery time, change maintenance and total charges unknown |

[Times](summary.json) are one serial software run. SDK export work differs
from the native JSON path. Timing does not isolate algorithm cost. The 73
fewer labels than curtailment come with a different error contract, and the
native sequential arm ties the SDK. No end-to-end saving has been established.

**Keep the example.** A pilot needs an owner-defined decision, a locked frame,
a reference capable of resolving the margin, justified error bounds, fresh
confirmation and an agreed loss for either wrong decision and for abstention.
Block replication by setup or installation. Count every failed attempt and all
human, elapsed and monetary costs separately. Use the same procedure on a
second untouched case. If matched quality requires a census, a conventional
check matches complete cost, or a required capability regresses, decline
the extension. No hardware operation or deployment approval follows.
