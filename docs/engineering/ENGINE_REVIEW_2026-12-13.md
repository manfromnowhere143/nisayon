# Qualifying the next change

**Research decision · public sources through 13 December 2026.**

Keep Nisayon's existing qualification engine. Test a narrow extension for
statistical evidence before adding an adaptive runtime. The defensible research
question is whether an engineer can qualify successive changes with fewer
measurements and less total work, while preserving the same acceptance criteria
and controlling mistaken decisions. Neither the present engine nor this review
establishes that advantage.

The comparison has become harder. Public work already improves robot software,
checks merged skills, transfers learned procedures and allocates evaluation
trials. Evidence reuse and sequential testing are also established subjects.
Combining these ideas is a research direction, not evidence of novelty. The next
result must identify an actual decision or cost difference that survives a
competent implementation of those alternatives.

This review covers all 25 entries in the existing engineering register and the
SDK and CLI as two additional surfaces. It reconciles retained experiments,
inspects selected source bodies, checks recent primary research and runs bounded
software controls. It is **not a completed body review of every component**.
The [matrix](engine-review-matrix-2026-12-13.json) records inherited evidence and
the new decisions; the [source ledger](engine-review-sources-2026-12-13.json)
distinguishes method inspection, abstract screening and execution. The historical
[3 December register](FRONTIER_2026-12-03.md) retains its original cutoff.

## What changes the decision

| Public alternative | Consequence for Nisayon |
| --- | --- |
| [RPG](https://arxiv.org/html/2610.02204v1), 1 October | Its development procedure checks individual skill changes, reruns the combined task suite after merging and rolls back regressions. Testing the combined change is already a competent baseline. Held-out evaluation is distinct from that development gate. |
| [DRIVE](https://arxiv.org/html/2612.13815v1), 8 December | Its sequential regret bounds and cost allocation are a direct comparator for decision-oriented acquisition. Stationary trial assumptions and the separate, experimentally untested bounded-drift mode matter. Ranking policies does not establish an absolute physical tolerance. |
| [AnyRank](https://arxiv.org/html/2610.14603v1), 10 October | Multiple-policy ranking needs explicit family-wise error control and a qualified pairwise subroutine. Tie handling and the exact implementation version belong in the comparison. |
| [e²RUA](https://arxiv.org/html/2612.10501v1), 7 December; [Robota-RSI](https://arxiv.org/html/2612.13193v1), 8 December | These already revise and consolidate robot harnesses. Their reported task results do not establish universal retention or complete engineering cost. Robota's quoted cost reduction is conditional on jointly successful layouts. |
| [Kinex](https://arxiv.org/html/2612.12448v1), 8 December | Typed devices, persistent asynchronous execution and explicit world time are serious runtime alternatives. Prefer an adapter to an owner's deployed stack over building another general robot runtime without a measured need. |
| [RobotArena∞360](https://arxiv.org/html/2612.15479v1), 9 December; [RobotDailyExam](https://arxiv.org/html/2612.15352v1), 9 December | Scorers and operational state need their own checks. A deterministic simulator predicate is inspectable, but its meaning still needs validation. A simulator-state verifier is not an independent physical instrument. |

Two adverse examples sharpen the experiment. A
[recursive harness study](https://arxiv.org/html/2611.39595v1) reports improved
task performance but fails its predefined safety criterion; unequal task
exposure complicates interpretation of the contact counts. Protected constraints
must cover hazards the agent's tools do not observe. In
[Social Harness](https://arxiv.org/html/2612.08766v2), recorded contexts support
physical replay and judged comparisons. Such a comparison does not regenerate
the human or environmental responses to a changed action. Nisayon must preserve
that distinction when admitting replay evidence.

The claim worth testing is therefore specific: **given an independently defined
task outcome and an admitted change, can scoped reuse plus valid acquisition
reduce complete qualification work at matched decision quality?** A result on
that question could make Nisayon useful alongside stronger policies and robot
runtimes. It would not establish a superior policy, a general robot operating
system or safe recursive self-improvement.

## What Nisayon already earns

The [combined-change study](COMPOUND_EVIDENCE.md) is decisive about the original
proposal. Existing Nisayon, a competent dependency workflow and full rerun each
produce 19 adoptions, one rejection and four unresolved outcomes across 24
assigned configurations. All three make 46 analytic observation calls; the
dependency and SDK plans agree. Reusing a fixed reference saves checks but no
observations in this fixture. Complete owner cost is unmeasured. Keep this as an
example; it does not justify a new composition primitive.

The finite engine already represents joint scenarios, identifies decisions that
remain ambiguous and searches a small enumerated action set. Its
[predictive analysis](../EDPI_PREDICTIVE.md) distinguishes relative regret from
absolute loss and admissibility. Its
[selector symmetry result](../../experiments/edpi_finite/SYMMETRY.md) explains why
the studied prior makes sophisticated rules tie cheap alternatives. A larger
planner would not repair that assumption.

The statistical record also predates this review. The
[N-SCORE correction](../experiments/results/sequential-confirmation-001/README.md)
retains a concrete false-positive counterexample, a source-bound correction and
98,304 native updates. It did not integrate sequential acceptance into Nisayon.
The [monitoring audit](../MONITORING_AUDIT.md) implements exact finite-population
inference under a frozen sampling design, including missing-label bounds. That
design is fixed-budget; it does not authorize optional stopping or inference
about a different population.

Measurement remains consequential. The
[camera study](../../experiments/camera_calibration01/README.md) cannot establish
metric accuracy from its image fits; the best training fit is not the best
withheld pose result. Shared reference error remains shared when more frames
are collected. The [repeatability contract](MEASUREMENT_REPEATABILITY.md)
preserves that limitation. The retained Braude record describes a visit and
preparation, not a completed pad-change experiment. No new physical execution
occurred in this review.

The [residual monitoring audit](../experiments/results/residual-monitoring-2026-10-28/README.md)
already shows why aggregate policy success is insufficient: among released
cohorts, a higher success rate can coexist with more accepted residual failures.
Those observations are associations across sessions, with supplied labels; they
are not a causal learning result or independent readjudication.

## Three executable boundaries

The [arithmetic audit](../../experiments/frontier_review01/README.md) adds exposed
development controls. It is not preregistered, independently evaluated or a
benchmark of acquisition policies.

First, under independent fair Bernoulli trials, a two-sided exact binomial test
at nominal 5% has a false-rejection probability of about **3.52% at the fixed
100-trial endpoint**. Applying that same fixed-sample test at every prefix raises
the probability of at least one rejection to **22.73%**. A Jeffreys-mixture
martingale crossing a threshold of 20 has **3.11%** crossing probability through
100 trials. These probabilities are exact rational path counts; decimals are
display values. Two enumeration strategies agree at all horizons one through
twelve. This comparison measures neither power nor cost.

For clarity, the mixture capital at sample size `n`, with `s` successes, is

```text
M(n,s) = C(2s,s) C(2(n-s),n-s) / [2^n C(n,s)].
```

It integrates a Bernoulli likelihood ratio against a fixed Beta(1/2,1/2) mixing
distribution. Under the stated fair-coin null it is a nonnegative martingale
starting at one; Ville's inequality gives an all-time crossing bound of 1/20.
Finite enumeration checks an implementation consequence, not that theorem or
the adequacy of a robot sampling model. See the
[confidence-sequence literature](https://arxiv.org/abs/1810.08240v10).

Second, policy and session can be aliased. Define the target population as an
equal mixture of two session types, but observe only A in session 1 and B in
session 2. One world has success rates `A=.8, B=.6` with zero session shifts.
Another has population rates `A=.6, B=.8`, with a common shift `+.2` in session 1
and `−.2` in session 2. Every cell has a valid probability, and both worlds have
zero-mean shifts over the target population. Both induce the same observed
session laws, although the better policy in the target population differs.
Collecting arbitrarily many observations within those same single-policy
sessions cannot distinguish the worlds. Randomized shared blocks or justified
drift restrictions can change the identification problem; a tighter confidence
interval alone cannot.

Third, the existing finite engine correctly withholds a candidate whose loss
is 8 when the absolute ceiling is 5, even though its alternative has loss 9.
Being the best available action is not sufficient to satisfy a requirement.

These controls support a future adapter boundary: evidence must carry its
estimand, sampling unit, population, uncertainty interpretation, dependence
premises, stopping rule and scope. A numeric interval without those premises
must not acquire the meaning of qualified physical evidence.

## Architecture decision

Keep acquisition suggestions outside acceptance authority. A candidate
statistical provider may produce a source-bound result for an existing declared
check. It cannot waive confirmation, rewrite the evaluator, choose an easier
endpoint after seeing results or turn a relative ranking into deployment
permission. The existing fixed protocol remains the fallback.

```mermaid
flowchart TB
    accTitle: Current qualification and a proposed statistical evidence boundary
    accDescr: An owner fixes the task, population and acceptance rule. Existing capture and qualification checks preserve evidence and required confirmation. A proposed statistical provider can supply scoped evidence only after its sampling and numerical obligations are checked. A separate proposal mechanism may suggest experiments but cannot change the acceptance rule. Portable review returns a scoped decision and does not grant deployment permission.
    O["Owner-defined task<br/>population · requirement · reference"] --> C["Existing captured evidence<br/>source · inputs · measured validity"]
    C --> Q["Existing declared checks<br/>applicability · receipts · assessment"]
    C -. "proposed input" .-> S["Proposed statistical provider<br/>estimand · sampling · stopping · bounds"]
    S -. "only after qualification" .-> Q
    P["Candidate experiment proposal"] -. "suggests permitted acquisition" .-> C
    Q --> F["Required fresh confirmation"]
    F --> R["Existing portable review<br/>support · reject · unresolved"]
    O --> Q
```

This is a proposed integration boundary, not a new API or autonomous dispatcher.
[DRIVE's pinned implementation](https://github.com/HamedKhosravi99/drive-code/tree/7d0377cb2ee915e246de404a88491403cd2eb688)
passed six smoke tests in an isolated environment. Its public checkout excludes
the live-study logs, so its published experimental results were not reproduced.
The adapter must respect binary versus graded paths and distinguish a shortcut
lower bound from a reportable upper bound. No upstream bug is asserted here.

For perception and control, retain replaceable interfaces. SenseShift6D offers
useful controlled sensor variation, but its reference construction does not
provide an independent metric error bound for this workcell.
[SCAPE](https://arxiv.org/html/2608.19425v1) needs paired target/surrogate data
and exchangeable calibration/test draws for its stated coverage;
[MA-ICP](https://arxiv.org/html/2611.29037v1) needs its mission-level sampling and
sensitivity assumptions. Neither is a universal permission to reuse old
evidence after a change. New perception, tactile or policy models remain
candidates until the actual sensor, task, runtime and costs justify a choice.

The matrix makes the same decision for the other subsystems: keep exact clock
and measurement semantics; do not infer physical slip from a controller flag;
require excitation and identifiability before physical parameter estimation;
and require task performance after a numerical solver substitution. The
retained solver experiments already show why a numerically successful replacement
can be an unsuccessful controller.

## SDK and CLI decision

The SDK and CLI should expose the qualification contract reliably. A framework
rewrite, more commands or a new serialization format would not by itself improve
that contract. The [SDK and CLI review](SDK_CLI_REVIEW_2026-12-13.md) checks public
compatibility, strict input handling, interruption evidence, machine-readable
results, packaging and portable review against current public guidance.

The targeted suite passed **318 tests**. A fresh current-source wheel was
installed outside Git with hash-locked runtime dependencies, and its reviewer
proof exercised adoption, rejection, incomplete evidence and portable review
without owner source. The installed check initially used the wrong expected
exit status for a nonexistent run directory; the corrected harness and first
failure are retained. This review found no new runtime defect requiring a patch
within those exercised paths. It does not qualify every API, platform or optional
backend. Package version `0.2.0` alone cannot identify current source behavior.

## The next proof and its stopping rule

Start from one consequential owner decision. If no owner case can yet be
admitted, continue offline qualification without calling it an independent pilot.
For the physical pad-change path, first establish that the independent reference
can resolve the decision margin and that restoration is repeatable. For a
statistical software experiment, first pin the endpoint, population, allocation,
reset/session blocks, trial limits and error budget. Do not open reserved outcomes
to invent these choices.

The [execution brief](../prompts/engine-next-proof-2026-12-13.md) specifies four
matched arms: full rerun, competent dependency selection with explicit combined
checks, unchanged Nisayon, and a candidate statistical provider only if it can
change the decision or complete cost. Add DRIVE or AnyRank where their decision
target and sampling premises match; use ARFE when evaluating factor-response
acquisition rather than silently treating its surrogate accuracy as acceptance.
RPG's combined-suite practice belongs in the conventional arm. Native tools and
a capable coding agent are part of that baseline.

All arms must retain false accepts, false rejects, unresolved decisions, missed
mandatory checks and results by condition. Freeze an absolute requirement and
regression tolerances separately from relative improvement. Count intake,
declaration, reference measurement, setup, resets, unsuccessful attempts,
acquisition, confirmation, review and maintenance. Report human effort, elapsed
time and charges separately; unknown costs stay unknown. A measured advantage
on the first case still needs a second untouched case under the frozen procedure.

Stop or retain only an example if ordinary combined checks achieve the same
result at equal or lower complete cost, if the reference cannot resolve the
margin, if dependence defeats the statistical premise, or if the improvement
loses required task capability. An abstraction earns inclusion by changing a
justified decision or reducing complete work at matched quality.

This is the next step supported by the public evidence. We cannot infer any
private team's current plan. The relevant public practice is concrete: independent
outcomes, controlled interventions, strong conventional baselines, adverse
controls, held-out conditions and retained failures. The ambition is substantial;
the claim remains limited to what those tests can establish.

Reproduction, exact results, source identities and verification receipts are in
the [review packet](../reviews/engine-review-2026-12-13/README.md).
