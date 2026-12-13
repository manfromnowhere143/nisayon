# Evidence after two changes

Two changes can each pass while their combination fails. This offline example
tests that boundary through Nisayon's existing applicability, execution and
portable-review interfaces. It adds a finite development fixture and a separate
reader; it changes no SDK code and introduces no new dependency or selector.

**Result:** all three methods reach the same 24 decisions. The SDK and competent
dependency baseline also select the same checks. Neither saves an observation
against a full rerun. See the [retained result](../../../docs/experiments/results/compound-change-2026-12-13/README.md).

## Run the complete example

From the revision containing this example, use the existing locked environment:

```sh
uv sync --frozen
compound_output="$(mktemp -d)"
uv run --frozen python examples/qualification/compound_change/run.py \
  --out "$compound_output/study"
```

The output directory must be new. One command freezes exact source identities,
executes all three arms, exports SDK bundles and independently recalculates the
recorded decisions. It needs no network after setup, model, account or device.
After environment setup, the retained execution command took 12.76 seconds on macOS 14.4 /
Apple Silicon, CPython 3.12.13. This is one observed run, not a performance claim.

The ordinary reviewer proof remains separate:

```sh
make reviewer-proof
```

## Review without executing the producer

The retained portable packet omits the original execution and input directories.
The reader checks its exact assignment, inputs, bounds, receipt bindings,
confirmation conditions and final decisions. It never imports the handlers or
executes the producer.

```sh
uv run --frozen python examples/qualification/compound_change/verify.py \
  docs/experiments/results/compound-change-2026-12-13 \
  --sha256 324d69c9b11aa6d5be7ec5e764ec861d9218274d5faf691b23b4efbebba4ebfc
```

Exit 0 means the records and their finite conclusions agree, including rejection
and unresolved outcomes. Invalid input or disagreement returns 2. A new run has
a new index digest in its receipt; never substitute a digest read from an
untrusted packet for the independently supplied expected digest.

## What is being tested

The original conveyor setting is 40 mm/s with 10 ms exposure. A changes commanded
speed; B changes commanded exposure. With the illustrative 1.4 mm limit, the
interaction case has:

| Configuration | Speed | Exposure | Nominal travel | Scoped relation |
| --- | ---: | ---: | ---: | --- |
| Original | 40 mm/s | 10 ms | 0.4 mm | Supported |
| A only | 80 mm/s | 10 ms | 0.8 mm | Supported |
| B only | 40 mm/s | 20 ms | 0.8 mm | Supported |
| A+B | 80 mm/s | 20 ms | 1.6 mm | Rejected |

Travel is an authored motion proxy, not image blur, localization accuracy,
manipulation success or safety. The generator knows the product-law answer.
The comparison therefore checks software composition and refusal, not discovery
of a physical interaction.

The counterexample compares product and additive predictions. They agree on
original, A and B, but predict 1.6 and 1.2 mm for A+B. Under only those prior
observations, no zero-query procedure can distinguish them. One suitably precise
combined-state observation distinguishes the finite hypotheses. The fixed
protocol additionally requires its own fresh confirmation calculation.
For benign combinations both hypotheses already support the same decision;
their conditional decision-information lower bound is zero. The executed
protocol is deliberately conservative, not a proof of globally minimal testing.

If actual velocity and effective exposure were independently known constant,
multiplication would follow directly. The alternative concerns an unqualified
coupling or compensation between commanded settings and effective operation;
it is not an alternative physical law under known premises.

The supplied uncertainty intervals are centered on exact synthetic values.
A nominal half-width below 0.2 mm separates the interaction hypotheses. A real
returned interval must itself lie wholly on one side of the limit. If its center
can err by ±epsilon and its reported half-width is epsilon, a worst-case
separation guarantee at these nominal margins requires epsilon below 0.1 mm.

## Existing mechanisms and their boundary

- `DependencyModel` binds full configuration, measurement contract, runtime,
  scoring, population and declared reset/history. The original reference and
  acceptance rule stay fixed.
- `execute_checks` takes one previous state. A and B receipts are not spliced
  into a combined acceptance. Changed-dependent observations and scoring run
  again; the fixed reference check can be reused.
- `BoundedObservation` and `compare_upper_bound` preserve missing, straddling
  and invalid states. An intact receipt alone cannot establish support.
- A separate observation executes for confirmation at a distinct initial
  coordinate. The existing condition store reserves it before execution. This is
  local non-reuse and fresh analytic execution, not independent physical evidence.
- `export_checks` and `explain_check_bundle` retain the actual execution,
  applicability reasons and incomplete records.
- The reader checks SDK custody and independently recomputes both observation
  phases and acceptance using integer/rational arithmetic. It does not trust the
  saved review verdict. The generic `check_measurements` reader is limited to its
  finite scalar contract and does not by itself check confirmation; no interval
  schema extension was added.

Order and reset are explicit dependencies. An unknown combined-state history
withholds execution and acceptance. A changed history invalidates observation
reuse in the controls. No measured remounting, physical reset or order-independence
result is claimed.

## Comparison and next decision

The unchanged [native selector](../applicability/native_selector.py) receives
the same declared facts and composite check as the SDK. The full-rerun arm
receives the same observation and confirmation requirements. All arms emit
pinned records checked to the same finite decision requirements; SDK export adds
its own custody records and measured overhead. This is not an isolated comparison
of selector speed.

Read the [frozen protocol](protocol.json), [primary-source comparison](prior-art.json)
and [complete-cost accounting](../../../docs/experiments/results/compound-change-2026-12-13/README.md#work-and-cost).
Safety-case maintenance, regression-test selection, factor-based evaluation and
lifelong learning are prior art. This study supplies no novelty or cumulative
learning claim from combining those ideas.

Do not build another selector on this evidence. The next requirement is one
owner-admitted change pair with an independent exposure-travel measurement,
calibrated uncertainty, actual reset/remount/order records and complete work
accounting, followed by an untouched case selected outside this development
fixture. The existing owner-comparison gates, including its applicable
confirmation requirements, remain unchanged.

The [finite joint-evidence addendum](../../../docs/experiments/results/compound-decision-proof-2026-12-13/README.md)
uses the existing identification engine to check eight exposed cases, shared
bias, incompatible evidence and separate measurement/confirmation obligations.
Its protocol and result are separate from this study's frozen 72-record packet.
