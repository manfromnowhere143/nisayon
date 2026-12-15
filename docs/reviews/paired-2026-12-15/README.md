# N116 · How many independent pairs would change the decision?

**15 December 2026.** With a five-point retention margin, 300 independent
pairs cleared the 80% development gate for a good change at 6% disagreement.
At 12% disagreement the fixed test accepted only 45.81% of otherwise good
changes. The group and betting rules stopped sooner on clear target failures,
but neither matched the comparison rule's decisions and coverage across all
six interior scenarios. **Keep the existing confirmation requirement.** No
complete-cost advantage, hardware result or general ranking follows.

[Protocol](protocol.json) · [Machine-readable decision](decision.json) ·
[Reproduction brief](../../prompts/n116-paired-inference.md) ·
[Exact implementation](../../../experiments/paired_inference/exact.py) ·
[Operating table](paths.json) · [Calibration](calibration.json)

## Corrections and provenance

At 18% disagreement the conventional Wald test's one-sided boundary error
was **5.38844%**. The **5.04905%** error belongs to the constrained score
test. They were confused in a preliminary explanation. The original
[calculation](../../../experiments/paired_inference/preflight.py) and
[results](preflight.json) distinguish both rows. This label correction
changes no N115 decision. The exposed fixed-test calculation preceded
N116. The [N116 protocol commit](https://github.com/manfromnowhere143/nisayon/commit/331c41bfb1c53d294e63fe205e27c3ce1305bef3)
precedes the new method comparison and sizing grid. Neither is an
independent confirmation.

**N115 is public.** Its folder uses a date. Inspect the
[original report](https://github.com/manfromnowhere143/nisayon/blob/b69e2eccc2dd118993f0e3c3999cf98e7b5e34f4/docs/reviews/verification-2026-12-15/README.md),
[registration](https://github.com/manfromnowhere143/nisayon/blob/cae04bf7dbdd43480da34aac7d7a3a37b493e524/docs/reviews/verification-2026-12-15/registration.json),
[120-block raw development archive](../verification-2026-12-15/development/rows.jsonl.gz)
and [producer](../../../experiments/fixed_weight/capture.py). The state
of Git today cannot prove independent custody at the time of testing.

[Reconstruction from 2,040 rows](forward.json) recovers all 15 forward
action-affecting changes. A high count means at least 8 of 120 mismatches
on any retained endpoint. Reverse directions, scoring, unrelated edits
and repeated declarations do not enter the denominator.

| Finite outcome | Above 6% | At or below 6% |
|---|---:|---:|
| Accepted | 3 | 2 |
| Rejected | 9 | 1 |

Nine of the 12 high counts would persist even under the best possible
rematching at fixed marginals. Discordance must be at least the absolute
difference in success rates. Large harmful effects are a poor basis for
sizing an equal-performance study. For the same reason, a low discordance
cannot establish success. The near-miss under normalization lost 7 early
lifts on 120 blocks and still fell below the 6% disagreement screen.

The existing matching gave lower discordance than the expected random
permutation on 34 of 45 endpoint comparisons. For A and B successes the
latter expected count is A + B − 2AB/120. This diagnostic preserves the
margins. It does not authorize rematching outcomes or selecting easier
resets. [Common random numbers](https://doi.org/10.1287/mnsc.38.6.884)
can help through positive covariance. A new test of paired perturbations
would need identical marginal reset laws and preassigned noise streams.

## Exact error accounting

Write the per-pair retained difference X as a gain (+1), tie (0) or loss
(−1). Let q be the probability of discordance and d the mean difference.
The probabilities of gain and loss are (q+d)/2 and (q−d)/2. The positive
claim tests d ≤ −0.05. The veto tests the opposite closed half-space.
For one required capability at a fixed look, the [score calculation](../../../experiments/paired_inference/exact.py)
uses the constrained maximum-likelihood estimate of q at d = −0.05.

1. For every discordance count, enumerate all gain counts. Verify that
   support increases and veto decreases as gains increase. At fixed q,
   gains conditional on the count are binomial. Thus the least favorable
   mean is on the boundary whenever it is feasible. For q below 0.05
   only the veto null is feasible. All discordances being losses is worst.
   The enumerated veto indicator for that case increases with the count,
   so q = 0.05 bounds it.
2. On the boundary, every admissible single-pair law is a mixture of
   q = 0.05 (loss probability 1/20, otherwise a tie) and q = 1 (gain
   probability 19/40, otherwise a loss). Condition on the number j of
   high-discordance draws. Compute the event probability for each j by
   exact integer binomial sums with denominator 40 raised to n. All
   301 coefficients at n = 300 are bounded by **4.759297555%** for the
   exposed positive threshold 1.70. Their maximum bounds every mixture.
   This convex-combination argument needs no grid interpolation.
3. The boundary risk is a Bernstein polynomial with those coefficients.
   Repeated midpoint subdivision bounds each child by its largest
   coefficient and lower-bounds the maximum by attained endpoints.
   Round down and up at each integer average. The resulting bracket for
   the supremum at n = 300 is **[4.554265789202%, 4.554265792326%]**.
   The earlier 4.7593% is a conservative upper bound, not the supremum.

This is an application of [unconditional exact paired testing](https://pubmed.ncbi.nlm.nih.gov/11414572/)
and [Bernstein subdivision](https://interval.louisiana.edu/reliable-computing-journal/volume-14/reliable-computing-14-pp-117-137.pdf).
The proof assumes IID pairs. It is uniform in q, not over dependence
between resets. Counts used for planning are numerical probability sums.
The integer certification applies to error control.

## A fixed budget and a separate sizing calculation

Target success is 0.97 under the good model, with zero true loss on
each of three endpoints. The joint decision requires all four. A single
false claim must cross its own 5% test. Any of four negative crossings
can veto, so each has 1.25%. The 1% monitor allowance is separate.

| Disagreement | Suggested n | Three independent retained endpoints at that n | First tested n with overall lower bound ≥80% | Lower bound there |
|---|---:|---:|---:|---:|
| 6% | 230 | 66.01% | 300 | 82.91% |
| 12% | 460 | 75.31% | 600 | 88.07% |
| 18% | 690 | 77.94% | 900 | 89.05% |

The last two columns use target power minus three retained failure
probabilities and the monitor allowance. This union bound permits
arbitrary dependence across endpoints under the specified marginals.
Only seven sizes were tested. These are sufficient examples for good
paths, not minima, veto power guarantees or new deployment budgets.

A variance sensitivity calculation with four resets per cluster gives
a standard-error multiplier of √(1 + 3ρ) under equal cluster sizes,
common variance and common intracluster correlation ρ. At ρ = 0.10,
0.25, 0.50 and 1 it is 1.14, 1.32, 1.58 and 2.00 respectively.
[Cluster-size assumptions matter](https://pubmed.ncbi.nlm.nih.gov/17094074/).
An inflated interval cannot repair an IID test. In 300 rows from
75 independent four-row sessions, one preassigned representative per
session supplies 75 independent units. With unqualified reset history,
hold the decision.

## Comparing the procedures at 300 pairs

The [operating table](paths.json) contains 100,000 common paths per
scenario, ten eligible models and one deliberate misuse control. These
are abstract endpoint laws, without a claim that they jointly describe
a physical robot. All methods have a third outcome, unresolved. The
[decision record](decision.json) charges every consumed pair, including
those preceding monitor holds. One pair supplies all four labels.

| Law | Fixed | Forced | Group | Betting |
|---|---:|---:|---:|---:|
| Good, 6% | 84.690 / 299.77 | 84.691 / 299.74 | 80.749 / 288.29 | 65.516 / 236.52 |
| Good, 12% | 45.807 / 299.64 | 45.807 / 299.23 | 41.089 / 297.61 | 21.137 / 280.37 |
| Good, 18% | 24.473 / 299.58 | 24.473 / 297.94 | 20.061 / 298.90 | 6.859 / 292.59 |
| Good, 12%, shared retained endpoints | 76.955 / 299.85 | 76.961 / 298.64 | 74.209 / 272.62 | 58.927 / 213.43 |
| Target harm | 99.095 / 299.55 | 99.289 / 219.18 | 99.044 / 177.50 | 97.477 / 102.73 |
| Retained harm | 67.331 / 299.66 | 67.337 / 299.33 | 64.413 / 275.24 | 48.284 / 254.78 |

Entries are percent correct / mean pairs. See [each row](paths.json) for
false approval, false rejection, unresolved, stopping histogram,
disagreements and pairs per correct decision. On the 12% independent
good model, fixed, forced, group and betting left 54.193%, 54.193%,
58.911% and 78.862% unresolved. No method met the 80% correct and
20% unresolved gates on every interior law.

The exact fixed comparator uses the final binomial and paired score tests.
Forced stopping propagates all possible terminal votes backward and checks
every ten pairs. Its statistical verdict matched the unmonitored fixed
test on every path. Monitoring through each method's own stop introduced
207 differences in the million eligible paths. The later fixed look can
hold a verdict already issued by the earlier method. A mandatory future
monitor would prevent a claim of decision equivalence at early exit.
N115's separate finite task decision remains a distinct reference.

Group looks spend 0.002, 0.008 and 0.040 per positive endpoint at
100, 200 and 300. Each negative route spends one quarter of those
amounts. We use exact marginal bounds and a union bound across looks.
This is conservative in comparison to joint boundary optimization.
The anytime method preserves the N115 bets and changes the monitors for
a common comparison. [Induced sequential tests](https://arxiv.org/abs/2501.03982)
and [horizon-aware betting](https://arxiv.org/abs/2603.19551) make it
inappropriate to generalize a loss for one betting strategy to all
sequential tests. A further contender must handle the composite paired
null and the complete three-way decision at equal quality.

### Monitor and cost limits

We conditioned on each indicator's observed count. Under exchangeable
ordering the half-split follows a hypergeometric law, and the number of
[runs has a conditional permutation distribution](https://www.ncss.com/wp-content/themes/ncss/pdf/Procedures/NCSS/Analysis_of_Runs.pdf).
For target and three discordance indicators at three looks, two tests at
1/2400 each give at most 1% family false alarms. The largest simulated
one-sided 95% upper limit was 0.5114%. The largest corresponding upper
limit on either decision error in the eligible models was 4.9400%.
These Monte Carlo intervals are per scenario. The analytic arguments
supply the conditional error guarantees.

**Failure witness.** With each reset copied four times as if independent,
every path triggered the monitor by the full horizon. Betting still
approved 30,684 of 100,000 paths before a veto could help. This stress
law is excluded from qualification. The [regression test](../../../tests/test_paired_inference.py)
preserves that count. Require valid sampling units before the first bet.
A later monitor cannot retract an issued decision.

At target harm, betting took 105.39 pairs per correct answer against
220.75 for forced stopping, but returned fewer correct decisions.
At 12% disagreement on a good change it took 1,326.42 against 653.25.
Under the registered gates a loss of decision quality bars a savings
claim. No complete cost was measured. The clean replay took 61.94
elapsed seconds including isolated installation, 18 tests and checks.
Synthetic simulation inside it took 14.63 seconds elapsed and 39.58
worker CPU seconds. These are nested costs. Model charges, owner effort,
failed setup, adoption, review and maintenance remain unknown.
No new purchase, hardware run or external review occurred.

## Reproduce and decide

From a full public clone with uv, Git and Python 3.12, run

```sh
bash experiments/paired_inference/replicate.sh
```

For the 12-of-15 audit alone use
`uv run --frozen --no-editable python -m experiments.paired_inference.evidence`.
The public data and scripts suffice. No checkpoint or private seed is used.
The [implementation commit](https://github.com/manfromnowhere143/nisayon/commit/b479c152294e3ba1505b88ab6234047b9490d829)
retains the tables and tests. This adds no production decision route.

Keep the [original confirmation obligation](../../evaluation/CONFIRMATION_OBLIGATION.md)
and N115 withdrawals in force. The reserve remains closed. Before another
selection experiment, require qualified reset provenance, a consequential
measured change, a matched baseline with complete costs and a separate
untouched incident under the [owner protocol](../../OWNER_COMPARISON.md).
The seeded benchmark and economic question remain open.
