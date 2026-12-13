# When can we stop inspecting accepted episodes?

A faster conveyor and a longer exposure can each pass a travel check and fail
together. Once the combined configuration needs a new check, how much of its
qualification record must an engineer inspect?

This example takes a **fixed frame of 40 accepted episodes**. At most eight may
fail an independent reference rule. In the all-success case, even if every
remaining episode failed after 32 reviews, the frame would still meet that
requirement. A different rule can stop after 13 successes if the owner has
accepted a specified probability of error. Confusing those two guarantees
would change the meaning of qualification.

The example uses authored inspection records and the existing Nisayon SDK.
[See all 80 comparisons and the smallest adverse example](../../../docs/experiments/results/sequential-audit-2026-12-13/README.md).
The reference rule here is a separate analytic calculation on synthetic
inputs. Its physical adequacy has never been tested.

## Reproduce the comparison

From the repository root after `uv sync --frozen`, run the following commands.
Use a new output directory for each attempt.

```sh
D=examples/qualification/sequential_audit
R=docs/experiments/results/sequential-audit-2026-12-13
uv run --frozen python "$D/run.py" --out .nisayon/accepted-study
uv run --frozen python "$D/enumerate_risks.py" --out .nisayon/accepted-risks.json
uv run --frozen python "$D/recheck.py" "$R" --sha256 75680ffa157cde1f94a6bfb640d69bcca836b8e4e4154020124012f4326e9221
```

The first command checks its own new records and prints the index digest.
Use that value and the new directory to review a fresh run. The third command
checks the retained run. Elapsed times, paths and bundle identities can differ.
The frozen draw orders, label prefixes and arithmetic can be checked exactly.
Only the first command calls the producer. Enumeration compares the two
boundary implementations without collecting labels.

```mermaid
flowchart TB
    accTitle: Which inspection labels count after a change?
    accDescr: The owner fixes a frame, reference and rule before any labels. The executor validates prior evidence or collects one assigned episode at a time. A separate confirmation is always attempted. A reviewer rederives the decision from pinned records.
    A["Fix frame, reference and rule<br/>Freeze random draw order"] --> B{"Applicable prior<br/>label record?"}
    B -->|Yes| C["Verify receipts and exact prefix"]
    B -->|No| D["Compute next assigned episode<br/>or stop before acquisition"]
    D -->|Next ID| E["Record request, then label"]
    E --> D
    C --> F["Recompute first permissible stop"]
    D -->|Terminal| F
    F --> G["Run fresh confirmation"]
    G --> H["Scoped review<br/>support · reject · unresolved"]
    H --> I["Separate reader<br/>replay arithmetic and verify receipts"]
    classDef record fill:#e8f1f8,stroke:#496985,color:#13283b
    classDef verdict fill:#14364b,stroke:#168aad,color:#ffffff
    class A,C,E,I record
    class H verdict
```

## Use one plan

Choose the method **before** collecting any labels.

| Method | What may stop the audit |
| --- | --- |
| `fixed` | Only the assigned endpoint. The provider also calls the SDK's [reference sensitivity calculation](../../../docs/REFERENCE_SENSITIVITY.md) at that endpoint. |
| `curtailed` | Stop if all valid suffixes would give the same terminal fixed decision, including an unavoidable unresolved result. Use this for decision equivalence. |
| `sequential` | Stop at a prespecified crossing. A wrong crossing has strictly less than 1/40 probability in each direction under the assumptions below. This may disagree with the fixed decision. |

The [input example](../../../docs/experiments/results/sequential-audit-2026-12-13/walkthrough/spec.json)
has one accepted stratum, a cap from 1 to the frame size, a maximum admissible
failure count and a joint upper bound on binary mistakes. The frame size is
limited to 256. The six bindings identify population, policy, runtime, evaluator,
input protocol and reference protocol. A reference digest identifies the
justification for the hard error bound. Use null for both fields if no bound
is justified. Do not substitute zero.

```sh
uv run --frozen python "$D/provider.py" freeze "$R/walkthrough/spec.json" --out .nisayon/new-plan.json
```

Retain the returned `plan_sha256` externally. Freezing draws a new random
schedule. Never attach earlier labels to that schedule. Give the collector only
the assigned episode and reference procedure. Begin with an empty JSON list
and follow `next_episode_id`. A label binds `plan_sha256`, `episode_id`,
`outcome` and `reference_sha256`. Valid outcomes are `success`, `failure`,
`unclear`, `unmeasured` and `invalid`. Only the last two permit a null reference.

The following replay uses the **retained plan**. The partial record has one
success. Resuming it with the same prefix stops at 32. The verifier needs only
[verify.py](verify.py), [contract.py](contract.py) and the installed SDK.

```sh
W="$R/walkthrough"
P=8046a08f58f501c8cf91f28d4d6d2603f3d24f31cd837e9ea1fe5ec6ec2e69f9
uv run --frozen python "$D/provider.py" assess "$W/plan.json" --plan-sha256 "$P" \
  --labels "$W/labels.json" --previous "$W/partial.json" \
  --previous-sha256 e3fad38eadc4d44188424d47e926fa41dce2df001f174162fe2c188d0ecdead7 \
  --out .nisayon/completed-audit.json
uv run --frozen python "$D/verify.py" .nisayon/completed-audit.json --plan-sha256 "$P" \
  --sha256 4abbf458717747cc2d466e94917a0b595f33e7f67ee980fcc3fd5966b5212c94
```

`plan_sha256` hashes the SDK's canonical JSON value. The external record,
previous record, bundle and index pins hash exact file bytes. The index's
`record_sha256` hashes the canonical packet. Obtain trusted pins separately.
For assessment and one-record verification, exit 0 means supported, 1 rejected,
2 invalid invocation or record, 3 unresolved. An unresolved record may request
another episode. A null next ID is terminal. Study verification returns 0 on
a faithful replay, including rejections. Argument errors use argparse diagnostics.

The CLI refuses overwrites, reordered draws, changed continuation prefixes,
labels after a stop and an implementation change on resumption. The runner
records each request before acquisition and retains interrupted attempts.
Use a new output and both previous-record arguments for a continuation.
A local file cannot prevent a caller from hiding a run, supplying false
premises or omitting the prior pin. Enrollment and custody belong to the owner.

## Decision mathematics

Let **K** be the number of true failures in a fixed population of **N** episodes,
**L** the maximum allowed, and **c** the cap. Support requires evidence against
K ≥ L + 1. Reject requires evidence against K ≤ L. The loss events are wrong
support and wrong rejection. Unresolved results remain visible. No policy
ranking, drift estimate, real-time control or inference about future runs follows.

At look t, f failures and u unknown labels give this set of possible true
prefix counts under a hard bound b on all incorrect binary labels.

```text
[max(0, f − b), min(t, f + u + b)]
```

The same bound must hold jointly for every prefix, including shared errors.
Unknown labels span both outcomes. Invalid references stop unresolved. If
the bound itself can fail with positive probability, the stated guarantee
is conditional on its validity. This example spends no extra risk on that
event. A hash alone cannot justify b.

**Fixed and curtailed.** Invert the two inclusive hypergeometric tails at c.
Let l be the greatest failure count for support and h the least for rejection.
Use strict tail probability below 1/40, with equality withheld. A completion
with all remaining labels adverse maximizes the upper endpoint. A completion
with all favorable minimizes the lower endpoint. If even the former supports,
or even the latter rejects, the fixed verdict is forced. If neither verdict is
reachable even under its best completion, stop unresolved. The claim concerns
valid suffix labels under the same rule. A later invalidation of the reference,
change in scope or unmet confirmation obligation voids the corresponding premise.

**Sequential.** For a fixed total K every binary order has probability
1 / C(N,K) under a uniform draw without replacement. To bound false rejection,
calibrate the upper crossing at K = L. To bound false support, apply the same
calculation to successes at N − L − 1. At each look take the largest contiguous
tail whose newly crossing mass plus all earlier crossings in this direction
satisfies `40 × crossing_paths < C(N,K)`. Remove its mass before the next look.
If the two critical regions overlap, narrow the support region. With missing
labels a crossing can be delayed, so neither calculation removes paths that
crossed only the opposite boundary.

[The producer](provider.py) propagates whole strings. With j marks after t
draws, the marked fraction of continuations is (K − j) / (N − t).
The [reader](verify.py) counts surviving prefixes instead, weighting each by
C(N − t,K − j). Both use integers. A decision requires every feasible prefix
count to cross the same boundary. Thus an erroneous decision implies that
the true path crossed that one-sided boundary somewhere. Coupling populations
by adding marks in one uniform permutation only raises every prefix count.
The adjacent null totals therefore bound the two composite error events.
This holds even with dependent outcomes within sessions because randomness
comes from sampling fixed episodes. It fails for reordered draws, adaptive
replacement, a changing frame or an unsupported error bound.

The budget applies to **one prespecified frame and claim**. It gives no family
guarantee across many changes, posterior probability of correctness, general
confidence sequence or estimate from a stopped sample. Installation order
is outside this stateless model. The same configuration hash cannot establish
the same physical state.

## Engineering decision

Keep an optional example behind [declared checks](../../../docs/EVIDENCE_APPLICABILITY.md).
The stronger conventional comparison implements the same rule for the same
number of reviews. No production dependency, public command, schema or release
authority changes. The [comparison](../../../docs/experiments/results/sequential-audit-2026-12-13/README.md)
records the conditions for reconsidering that decision.

| Decision area | Primary comparison and reason | Verification and limit |
| --- | --- | --- |
| S14, S17, S22 | [Kato and Nakagawa, v2, 13 August 2026](https://arxiv.org/html/2604.06116v2), §§3–5, give the closest finite audit construction. We use adjacent nulls, integer mass, a strict threshold, separate one-sided recursions and conservative completions. | Two arithmetic implementations and exhaustive small paths. This is an adaptation. We did not reproduce their simulations or optimize the schedule. |
| S14, S17 | [Waudby-Smith and Ramdas, v4, 8 January 2021](https://arxiv.org/html/2006.04347v4), §2, provide time-uniform inference without replacement. [Bounded-vector confidence sequences, v2](https://arxiv.org/abs/2402.03683v2) and [ALPHA, v9](https://arxiv.org/abs/2201.02707v9) offer other sequential constructions. | A single threshold permits exact enumeration here. Only the first paper's construction was examined in detail in this row. No efficiency ranking follows. |
| S14, S18, S20 | [DRIVE, v1, 8 December](https://arxiv.org/abs/2612.13815v1) targets policy regret. [AnyRank, v2, 16 October](https://arxiv.org/abs/2610.14603v2) targets policy ranking. The [earlier review](../../../docs/engineering/ENGINE_REVIEW_2026-12-13.md) also covers combined changes. | Neither ranking nor relative regret answers the absolute failure-count question. The matched baselines use the identical frame, sentinel and absolute threshold. |
| S21, S23, S24 | The existing [monitoring audit](../../../docs/MONITORING_AUDIT.md), [SDK and CLI review](../../../docs/engineering/SDK_CLI_REVIEW_2026-12-13.md) and dependency receipts supply the fixed fallback and portable records. | Recheck without handlers, verify interruption and mutation controls, and test an installed wheel. The study reader uses internal bundle readers pinned to this checkout. The public SDK surface stays unchanged. |
