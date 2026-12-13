# Compounded change: the existing composite check is sufficient

13 December 2026. Authored offline development fixture. Local result only.
Base source: `8152cbe9a0302cc2e8b7519e287a4e56cd3c34d9`.

**No new selector is justified by this result.** Existing Nisayon and the
competent dependency baseline agree on all 24 decisions and all 24 check plans.
All three arms make 46 analytic observation calls. The full rerun repeats 17
additional fixed reference checks but acquires no extra observation. Complete
cost and physical value remain unknown.

The [example](../../../../examples/qualification/compound_change/README.md)
gives the single execution and offline-review commands.

## Assignment and result

The original, A-only, B-only and A+B configurations are assigned under the fixed
1.4 mm upper-bound rule. The original reference is never promoted to the most
recent candidate. All original/A/B relations are supported. The combined rows
are:

| Case | A speed / B exposure | Recorded A+B interval | All three decisions | Reason |
| --- | --- | --- | --- | --- |
| Benign | 60 mm/s / 15 ms | [0.85, 0.95] mm | Adopt | Entire interval is within 1.4 mm |
| Interaction | 80 mm/s / 20 ms | [1.55, 1.65] mm | Reject | Entire interval exceeds 1.4 mm |
| Straddling | 70 mm/s / 20 ms | [1.32, 1.48] mm | Unresolved | Interval crosses the fixed limit |
| Missing | 80 mm/s / 20 ms | Missing | Unresolved | No numeric observation or successful substitute |
| Imprecise | 80 mm/s / 20 ms | [1.35, 1.85] mm | Unresolved | Declared precision cannot settle the decision within budget |
| Unknown history | 80 mm/s / 20 ms | Not acquired | Unresolved | Required combined-state history is unknown |

Each arm has **19 adoptions, one rejection and four abstentions** over 24
assignments. No false acceptance or false rejection occurred against the frozen
bounded-observation reference. Against the source-known nominal value, the
straddling case is exactly at the acceptable limit but is still withheld; that
missed certification opportunity is retained. Two other unresolved cases have
nominally excessive travel but insufficient observations; the unknown-history
case is not an admitted physical-state comparison.

The product and additive hypotheses share the three prior nominal observations
0.4, 0.8 and 0.8 mm. Their combined predictions are 1.6 and 1.2 mm. Naive addition
would incorrectly accept the exposed interaction control. This is a counterexample
to that inference, not a claim that a competent conventional tool uses it.

The information lower bound concerns only those three prior observations and
the two named hypotheses. The fixture author knows the generator. Source access
and an authored reserved subset do not establish blinded hypothesis discovery.
The executed protocol uses a diagnostic and a distinct confirmation calculation;
it does not establish minimum work over every possible valid procedure.

## Work and cost

| Arm | Checks executed | Fixed reference checks reused | Analytic observation calls | Observed intervals | Sum of measured row wall times |
| --- | ---: | ---: | ---: | ---: | ---: |
| Existing SDK + composite check | 144 | 17 | 46 | 44 | 10.3432 s |
| Existing dependency baseline | 144 | 17 | 46 | 44 | 0.0367 s |
| Full rerun | 161 | 0 | 46 | 44 | 0.0338 s |

The unknown-history row executes no checks. The missing row makes two analytic
attempts but produces no observed interval. No physical measurement occurred.
Only the fixed reference check is reused across configurations; A's and B's raw
observations are not transferred to A+B. All original records remain inspectable.

The full execution command took **12.76 s** after environment setup. The internal workflow clock through offline
review was **12.6484 s**: production **10.4531 s**, followed by offline review
**2.1940 s**, plus intervening file operations. These clocks are one run on
macOS 14.4 / Apple Silicon with CPython 3.12.13 and cached installation.
SDK rows include **4.9096 s** of bundle export and explanation generation;
that time is already inside their row totals. They also include actual SDK
identity/receipt checks. These are measurements of these different recording
paths, not an isolated selector-speed benchmark.

| Required work | What was recorded | Limit |
| --- | --- | --- |
| Intake and preparation | 0.00544 s of program setup and source freezing | Active human intake/design/review unmeasured |
| Dependency declaration checking | 0.00072 s, already inside setup | Does not price a domain expert's review or prove completeness |
| Execution, checks and analytic resets | Per-row clocks and exact call counts | No physical setup/reset time measured |
| Measurements and repeats | 46 calls per arm, zero extra repeats, 44 observed intervals | Authored arithmetic; no sensor acquisition costs |
| Export and offline review | SDK export clocks and common 2.1940 s review | External reviewer effort unmeasured |
| Confirmation | Fresh analytic call at a distinct starting coordinate | Same invariant travel law; no independent physical evidence |
| Adoption and maintenance | Unknown | Not imputed as zero |

No hypothetical laboratory prices were assigned. **Complete cost is null in all
three arms.** The dependency baseline is slightly slower than full rerun in this
single tiny fixture; no noisy timing difference is promoted into an economic
advantage. A repeatable speed claim would need a separate runtime protocol.

## Verification and provenance

The initial protocol commit was `a98cf037`. Before any result generation,
measurement-center uncertainty was corrected in `efa89ed68b425f4a5cc48e7bed2e11ef49df7120`.
The final protocol digest is
`9769d19f6bb7534ca57d9c1d0f41e110c0484a345cf5fc6ac91b48d0d684b953`.

The [index](index.json) binds all 72 records, source snapshots and SDK packets.
Its expected SHA-256 is
`324d69c9b11aa6d5be7ec5e764ec861d9218274d5faf691b23b4efbebba4ebfc`.
The [verification](verification.json) recomputes assignments, both observation
phases, uncertainty verdicts, freshness and final decisions without producer
execution. [The command receipt](receipt.json) separates production and review
time. Absolute paths in retained provenance are historical locations, not
requirements for review.

The packet contains 24 existing-format SDK bundles, including the unresolved
history record. Original execution/input directories are omitted from this
portable copy; relocated review passes. Native arms retain their own bounded
records with source and input identities. No records authenticate physical
execution or the person who produced them.

The 23 study-specific controls pass. They include re-signed false acceptance
and self-consistent wrong observation, missing/duplicate/unknown assignment,
confirmation overlap, absent reservations, invented costs, missing/stale SDK
receipts, changed history and verification with producer/executor calls forbidden.
Existing SDK regression checks and the ordinary reviewer proof are recorded in
[the local verification record](../../../reviews/compound-change-2026-12-13.json).

The reserved-development label controls execution order only. Cases, formulas
and the benchmark are authored and exposed. It grants no independence, untouched
transfer, external owner acceptance or population inference.

## Decision and one owner requirement

Keep the existing SDK and composite check. The study gives no reason to add a
general selection engine, hardware adapter, dashboard or shared framework.

An owner case must provide independently calibrated object-plane travel during
actual exposure, an uncertainty interval that lies wholly on one side of the
task limit, and actual reset/remount/order records. At the nominal 0.2 mm margins,
a worst-case guarantee with both bounded center error and interval half-width
epsilon requires epsilon below 0.1 mm. The nominal synthetic 0.2 mm separation
is not a substitute for this measured obligation.

That case also needs a consequential engineering choice, matched conventional
workflow and complete work accounting. Another genuinely untouched case must
then be selected outside this study. Linux execution, physical validity,
image/task outcomes, external costs and cumulative learning remain unverified.
