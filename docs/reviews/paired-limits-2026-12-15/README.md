# Can a different stopping rule rescue 300 paired resets?

**No, for two of the good changes in [N116](../paired-2026-12-15/README.md).**
At 12% disagreement, the fixed test approved 45,807 of 100,000 good
synthetic changes. Under the same observation model, even a randomized
rule with access to all 300 pairs can approve at most **59.601%** while
controlling false approval at 5% across the allowed laws for one change.
The requirement was 80%. At 18% disagreement the ceiling is **43.111%**.

[Exact calculations](bounds.json) · [Implementation](../../../experiments/paired_limits.py) ·
[Second calculation](../../../tests/test_paired_limits.py) · [Original protocol](../paired-2026-12-15/protocol.json)

| Disagreement on each retained outcome | N116 fixed approvals per 100,000 | Any valid rule at 300, upper bound | At least this many pairs for 80% | One sufficient example for good changes |
|---|---:|---:|---:|---:|
| 6% | 84,690 | 88.466% | 247 | 290 |
| 12% | 45,807 | 59.601% | 454 | 520 |
| 18% | 24,473 | 43.111% | 668 | 750 |

These three good models have independent retained differences, equal
candidate and reference performance on each, and 97% target success.
The columns give necessary and sufficient examples, leaving the optimum
open. With three **identical** retained differences at 12%, the fixed
rule approved 76,955 of 100,000. The one-stream bound is **79.148%**.
Other dependence structures can change the answer.

This is an exploratory mathematical follow-up to public source
[6ba4be07](https://github.com/manfromnowhere143/nisayon/commit/6ba4be07cf82e4b80f2f1a98e570453d896f07d6).
The original seven planning sizes, all negative findings and the closed
reserve stand. There was no new robot run, owner comparison or spending
decision. The examples here do not change the 300-pair protocol.

## What a pair can tell us

One observation consists of target success and three signed differences,
each candidate success minus reference success. The observations are IID
across reset blocks. For each retained outcome let q be the probability
of a disagreement and d its mean difference. Gain, loss and tie have
probabilities (q+d)/2, (q−d)/2 and 1−q. Both q and d may vary under the
null. The procedure receives no source of information outside these blocks
that distinguishes the competing laws.

A valid approval requires target probability above the 0.90 boundary
and all three differences above the −0.05 boundary. As in N116, control
approval on the closed null at 0.05. The same bound follows by continuity
from strict violations at a finite horizon. A single failed requirement
suffices to make approval erroneous. No split of the positive budget
across four endpoints enters this proof. Reporting separate claims or
screening many changes would pose a different problem.

The old [confirmation obligation](../../evaluation/CONFIRMATION_OBLIGATION.md)
applies to assigned conditions. Under a separate IID target model, 32
successes give a one-sided 95% lower limit of 0.91063. Even 29 successes
in 29 clear the 0.90 target alone, since 0.9 raised to 29 is 0.04710.
Those counts say nothing about three paired differences or unobserved
reset dependence. The [31/32 sender](../../experiments/results/lift-sender-2026-12-14/README.md)
still failed its finite obligation.

## Why the limit extends beyond the four tested procedures

Let P be one good law. For each i, build a boundary law Qᵢ by changing
only the i-th retained stream to disagreement q₀ and difference −0.05.
Keep the other two streams at P. Use the same target mechanism under
every law. Pick i once for the whole experiment. The average Q of these
three **path laws** is a mathematical device. Each Qᵢ separately is IID.
A fresh choice of i at every reset would invalidate this argument.

A rule that stops early can ignore the rest of a length-n record.
Write φ for its probability of approving given that whole record, so
0 ≤ φ ≤ 1. Unresolved and rejected both contribute zero. Since each
boundary approval probability is at most α, their average is also at
most α. For any nonnegative λ,

```text
E_P φ = λ E_Q φ + E_P[(1 − λ Q/P) φ]
      ≤ λ α + E_P[(1 − λ Q/P)₊].
```

This is the [Neyman–Pearson bound](https://doi.org/10.1098/rsta.1933.0009)
applied to a mixture as in
[Elliott, Müller and Watson, Lemma 1](https://www.princeton.edu/~umueller/nuisance.pdf).
It applies to any rule meeting the stated uniform error guarantee,
including a joint rule, [induced sequential test](https://arxiv.org/abs/2501.03982v5)
or [horizon-aware bet](https://arxiv.org/abs/2603.19551v2).
A better order of inspection can still reduce average work.

| q | n | q₀ | λ | Approval upper bound |
|---|---:|---:|---:|---:|
| .06 | 246 | .083 | 3.35 | .799023070 |
| .12 | 453 | .133 | 3.13 | .799718523 |
| .18 | 667 | .188 | 3.09 | .799672642 |
| .06 | 300 | .082 | 2.34 | .884654869 |
| .12 | 300 | .133 | 4.18 | .596005197 |
| .18 | 300 | .189 | 4.07 | .431102214 |

A rule using fewer pairs could be run on the longer record. Each
exclusion therefore covers every smaller cap. I searched for useful
q₀ and λ values numerically and verified the listed rational choices
directly. Any one valid witness suffices. I make no claim that these
are least favorable. The shared case changes all three copies together
with q₀ = .136 and λ = 2.90. The bound would need reworking for externally
known disagreement, informative covariates, a different observation
channel, active changes to the reset distribution or a narrower null.

### How the calculation rounds

For one stream enumerate every (discordance count, gain count). At 300
there are 45,451 cells. Let p and r be the good and boundary masses in
one cell. The corresponding likelihood ratio is r/p, since the count
multiplicity cancels. The three-stream expression uses the **sum**
of three independent values X = λr/(3p) inside the positive part.

The implementation distributes each mass over the two adjacent grid
points bracketing X while preserving its mean. The positive part of
one minus the sum is convex in each argument, so each interpolation
can only increase its expectation. A value at or above one contributes
zero in any combination. Discard it without renormalizing. Round the
remaining bin masses up in units of 10⁻¹⁶, then sum the nonnegative
terms using two prefix sums. The ratio grid has 1,024 intervals.
The final upper bounds round up to billionths. Integer operations and
rational comparisons decide every exclusion.

The [tests](../../../tests/test_paired_limits.py) enumerate ordered
two-reset paths directly. At all six full horizons they also use direct
binomial coefficients, round X down on a 16,384-interval grid and cube
the resulting probability polynomial with integer arithmetic. This
second upper bound independently excludes the same caps. Both calculations
come from this review. [Doroshenko et al.](https://arxiv.org/abs/2207.04380)
provide related conservative discretization methods for likelihood
ratios. Here the sum arises from mixing whole experiments.

## Which models can describe a Lift?

Under the [original scoring rule](../../../src/nisayon/verification/frame.py),
holding above 0.84 m throughout steps 76–80 implies finishing above
0.84 m. The [development heights](../verification-2026-12-15/development/rows.jsonl.gz)
give 1,239 holds and 1,244 finishes across 2,040 runs, with five finishes
without a hold. The scoring-only variants with a stricter final threshold
have different logic.

With independent target and held difference, a held gain and a failed
target occur together with probability .03q/2 on a good pair. Over
300 pairs the chance of at least one such impossible combination is
23.67%, 41.75% or 55.56% at the three disagreement rates. These are
model probabilities. N116 remains a useful abstract comparison.

The limit survives a repair to that logical mismatch. Keep the three
signed differences independent. Realize a gain, tie or loss as
(reference, candidate) = (0,1), (1,1) or (1,0). Fail the candidate's
target only on a held loss, with conditional probability .06/q using
the **good** q in both worlds. Give the reference a successful finish.
The target then fails with probability .03 under P and remains below
.10 failure at each listed boundary. Its conditional factor cancels
from every likelihood ratio. The same construction works for identical
streams. The tests realize the bits with height sequences and check
them against the actual scorer. No dynamics are inferred.

There is also a measurement question. At equal performance a held
loss occurs with probability q/2. Thus 97% target success forces at
least q/2 − .03 probability of a finish without a hold. At 18% this
requires six percentage points. The five [finite forward passes](../paired-2026-12-15/forward.json)
had 0, 0, 1, 1 and 1 such finishes out of 120 each. They share resets
and differ from the assumed good law. Do not use the model rates as
estimates of a deployment.

## A separate limit on detecting harm

N116 tested one retained loss of ten points at q = .12. For a veto
using only that stream with budget .0125, compare this harmful law
against q₀ = .09 and d = −.05. The one-stream calculation at λ = 10.54
bounds correct veto at .713687958. If each other local veto observes
only its unchanged stream and has the same budget, their union adds
at most .0375. Even together they cannot exceed **75.119%** by 300.
This argument requires the local budgets and information restriction.
It does not exclude every joint rejection design.

## A sufficient fixed calculation

I kept the [N116 score ordering and integer size check](../../../experiments/paired_inference/exact.py)
and examined additional sizes after seeing the results. At 750 IID
pairs use a single statistical look. Approve if the target has at least
689 successes and each retained score exceeds 1.68. Reject if the
target has at most 655 successes or any retained score is below −2.33.
Otherwise hold. A diagnostic alarm also holds. The count regions are
disjoint. Each positive test has size at most .05 and each negative
test at most .0125 by exact binomial or Bernstein coefficient bounds.
The latter four protect against any false rejection by the union bound.

Allow up to .01 probability of losing a decision to diagnostics under
each IID law. For example the original three N116 diagnostic looks can
remain at 100, 200 and 300. Charge that full allowance even if no alarm
occurs. For good changes take target power minus the three marginal miss
probabilities and the allowance. For harmful changes use the relevant
veto power minus the allowance. This avoids an unjustified
[product of marginal powers](https://www.sciencedirect.com/science/article/abs/pii/S0167715210003445).

| N116 interior model | Lower bound on correct decisions at 750 |
|---|---:|
| Good, 6% | 98.9636% |
| Good, 12%, independent or shared | 94.9596% |
| Good, 18% | 80.0127% |
| Target success .80 | 98.9999% |
| One retained loss .10 at 12% | 97.3077% |

These bounds allow arbitrary dependence within a block under the stated
marginals. Each also leaves at most 20% unresolved. The smaller 290
and 520 examples certify good-change power only. The 750 example clears
the hardest requirement by **0.0127 percentage points** after rounding.
Small changes in the assumed law can matter. This analytical calculation
does not pass the original simulation, cost, comparator or external
review gates. A larger cap alone earns no savings claim.

## Reproduce

Use a fresh checkout with the locked simulation extra. The reference
calculation uses Python integers and fractions. The tests also compare
the resulting tails with conditional binomials from SciPy.

```sh
uv sync --frozen --python 3.12 --extra simulation
.venv/bin/python -m experiments.paired_limits > .venv/paired-bounds.json
cmp .venv/paired-bounds.json docs/reviews/paired-limits-2026-12-15/bounds.json
.venv/bin/python -m pytest -ra tests/test_paired_limits.py tests/test_paired_inference.py tests/test_fixed_weight_verification.py
```

On an M1 Pro with Python 3.12.13 the calculation took 8.38 s elapsed
and 94,797,824 bytes peak resident memory. The separate 26-test run
passed in 23.29 s. Replaying N116 from its own source also reproduced
the four tables and passed 18 tests in a 61.65 s isolated run including
setup. These timings cover arithmetic and software, excluding owner
work, experiment acquisition and review. The
[owner comparison](../../OWNER_COMPARISON.md) still requires independent
measurement, a matched workflow, full costs and another untouched incident.
