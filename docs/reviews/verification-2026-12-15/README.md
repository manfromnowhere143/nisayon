# When a quiet sample misses a lost lift

**15 December 2026 · Simulation study · Cost and agreement claim withdrawn.**

Reducing the translation commands of a fixed Lift policy by 5% left eight
sampled resets unchanged. The short probe approved the change. Over all
120 resets the robot lifted early enough on 101, down from 108. The agreed
limit was 102. The final lift count alone, 109, would have passed.

The best tested exact procedure was simple. Check the 32 required blocks
and continue until no possible result on the remaining blocks can change
the answer. It reproduced every exhaustive decision using **9,843 of
12,240 candidate checks**. Guarded reuse needed 12,156. Requiring the
registered rate decision as well left 78 of 102 assignments unresolved.
The most consequential finding is the loss of discrimination even on good
changes. The joint rule accepted one of 23 distinct finite positives.

[Registration](registration.json) · [Design](DESIGN.md) · [Requirements](requirements.json) ·
[Certificate](certificate.json) · [Failure ledger](anomalies.json) ·
[Replication](#reproduce-the-tables) · [Installed results](COMMANDS.md#installed-results) · [Review brief](REVIEW.md)

## What was fixed and what was observed

The public audit at `7902b76d` covered 0.3.0rc5. Twelve subsequent commits
through `2e5dea2d` added the [whole-change review](../decision-2026-12-15/README.md),
the output-path correction and the [measurement screen](../coverage-2026-12-15/README.md).
That 0.3.0rc7 tree is the installed baseline. The [inventory](requirements.json)
indexes 11,689 blocks in 420 public Markdown files. Every assertion without
its own assignment is unverified for this study. This is conservative
text coverage. Individual historical assertions still require review.
Existing findings retain their original scope.

The [producer](../../../experiments/fixed_weight/capture.py) was committed
at `9b526fe35c5bd0c23dec6d9a183d673318d98a8f` before the eight pilot
blocks. The observed pilot disagreement ranged from 0 to 8 of 8 across
doses and endpoints. That is too little information to estimate one
representative correlation. We kept 300 as a simulation cap, with the
disagreement grid specified in the registration. The local annotated tag
`preregister/fixed-weight-20261215` points to
`cae04bf7dbdd43480da34aac7d7a3a37b493e524`, after the pilot and before
development acquisition. The [development seeds](dev-seeds.json) are public.

A separate lane prepared a private challenge and reset vault without the
selector implementation. Only the two digests in the registration were
used here. A shared machine provides no independent custody. The public
development factors were known to the designer. Analysis code was completed
during development. The ordering of the probe, the precise discordance test
and the treatment of joint abstentions are development implementations.
They have no prospective qualification. No reserved answers were opened.
The registered stop applies because G3 failed, A2 was unavailable for the
required estimand and owner costs are unknown.

One fresh environment, policy state and reset per run, 80 closed-loop
actions, fixed BC-RNN weights, CPU only. The [pilot](pilot/receipt.json)
contains 136 runs. The [development capture](development/receipt.json)
contains 2,040. Every paired initial fingerprint matched. The 128
metadata-only reruns matched entire trace digests. The measured heights
are post-step simulator state, checked against the simulator predicate at
every step. A position offset simulates an observation error. It cannot
establish physical calibration. No hardware was touched.

We measured 15 action-affecting doses in both directions, three stricter
scoring rules over the same trace and one unrelated edit. There were 23
finite acceptances and 11 rejections. Each of the 34 comparisons was
replayed under all three dependency declarations. **The 102 assignments
share the same 120 reset blocks.** They form a census of this test frame.
They do not supply 102 independent robot trials. Each endpoint resolves
one count in 120. Labels and totals for all endpoints, schedules, mutations,
control identities, discordances and costs are in [frame.json](frame.json)
and [costs.json](costs.json). A zero denominator means no tested case.

## Which experiments changed the decision

| Method | Match / 102 | False approvals / 33 | False blocks / 69 | Unresolved | Fresh checks | Simulated seconds per match |
|---|---:|---:|---:|---:|---:|---:|
| A0 exhaustive | 102 | 0 | 0 | 0 | 12,240 | 480.0 |
| Exact early stop | 102 | 0 | 0 | 0 | 9,843 | 386.0 |
| A1 declared dependencies | 78 | 8 | 16 | 0 | 6,256 | 320.8 |
| A3 frozen SDK routing | 78 | 8 | 16 | 0 | 6,256 | 320.8 |
| A4 finite component | 102 | 0 | 0 | 0 | 12,156 | 476.7 |
| A4 with rate decision | 24 | 0 | 0 | 78 | 12,240 | 2,040.0 |
| A5 eight-row probe | 99 | 3 | 0 | 0 | 9,360 | 378.2 |
| Same rate rule alone | 24 | 0 | 0 | 78 | 10,308 | 1,718.0 |

A1 is a two-stage cache keyed by declared changes. A3 uses the
[installed SDK actions](sdk.json) with identical scores and decision
code. All **34 correct declarations** gave the exhaustive answer for
both. The 68 mutated declarations included omission, unnecessary invalidation
and confusion between scoring and acquisition. Both methods falsely approved
the same four changes twice each. The planner cannot detect a missing edge
from the declaration itself. These are routing proxies. The deployed SDK
never approved a robot from this replay.

A5 missed the same normalization loss three times. A4 assessed the 32
suffix blocks first, then 60 of 88 earlier blocks in a seeded permutation.
The old labels predict the new ones. Under a scoring declaration we rescore
the earlier trajectory. For each endpoint count the gains and losses
against those predictions. Add the difference in their projected totals
to the known prediction total. Decide using bounds on the two totals,
never the point prediction. Invert the hypergeometric tails at 0.05/16
over four endpoints, two signs and two tails. Intersect with feasible
signs given the known predictions. Require the one-sided 95% upper bound
on discordance to be at most 5% for every endpoint and the bounded
decision to be unambiguous. Otherwise finish all 120.

The bounds assume a uniform subset drawn independently of fixed potential
outcomes. The observed-order replay alone cannot establish that premise.
[Residual controls](../../../src/nisayon/verification/residual.py) check
100,000 draws for each of 55 observed sign tables including null and wrong
predictions. The largest observed miss count for a single untrimmed residual
interval was 284. The [tests](../../../tests/test_fixed_weight_verification.py)
also enumerate every possible single-sign population total. Correlation
within a fixed frame does not require a frame-level independence assumption
for random subset draws. These calculations do not establish a future
reset distribution. Only one change saved any checks.

A4 requires agreement of finite and statistical decisions. For a given
change it returns unresolved if either is missing or they conflict. The
120 available fresh observations can end before the 300-block cap.
The 32 suffix rows serve the study comparison only. The historical
[confirmation obligation](../../evaluation/CONFIRMATION_OBLIGATION.md)
still requires its own fresh evidence.

| Change | Assignments | G2 missed / adverse | G3 matches | A4 holds | Decision on combined claim |
|---|---:|---:|---:|---:|---|
| Calibration | 18 | 0/3 | 3 | 15 | WITHDRAWN |
| Timing | 18 | 0/9 | 6 | 12 | WITHDRAWN |
| Observation | 18 | 0/9 | 9 | 9 | WITHDRAWN |
| Normalization | 18 | 0/9 | 6 | 12 | WITHDRAWN |
| Reset | 18 | 0/3 | 0 | 18 | WITHDRAWN |
| Scoring | 9 | — | 0 | 9 | WITHDRAWN |
| Unrelated | 3 | — | 0 | 3 | WITHDRAWN |

G2 here counts false acceptances on measured losses of at least five
percentage points that also required rejection. G3 counts every unresolved
assignment against agreement. All seven classes fail G3. We have neither
the matched complete costs for G4 nor an eligible A2 for G5. The rate-only
control made identical decisions at lower measured demand. No class
qualifies for the cost claim.

## Error control and power

The unit is one reset block. The four tests address a single joint claim.
Absolute success must reach 0.90 and each paired difference must be at least
−0.05. Use the 0.10 loss margin only as a separate stress tier. For target
outcome `Y` the positive and negative likelihood ratios compare Bernoulli
0.97 and 0.80 with 0.90. For paired difference `D` the respective
multipliers are `1 + 0.55(D + δ)` and `1 − 0.45(D + δ)`.

Under each directional null the corresponding factor has conditional
mean at most one at every history and is nonnegative. Thus the chance
of crossing 20 under a positive null is at most 1/20. If any required
claim is false, joint acceptance requires that particular crossing.
There is no alpha split for joint acceptance. Rejection by any of four
routes instead uses 80, giving a union bound of 4/80. A negative tie
vetoes. A flag at the same look takes precedence. No individual endpoint
or simultaneous family of deployment changes is licensed. This follows
[intersection-union testing](https://www.public.asu.edu/~rlberge1/papers/statsci96.pdf)
and [bounded betting](https://arxiv.org/abs/2010.09686). The factors
are simple fixed bets. They are not optimized for all disagreement rates.

The [operating table](operating.json) retains the full stopping histogram
and the one-sided 95% binomial upper limits for each null. G1 passed in
the 21 modeled scenarios. The largest upper limit was 0.047944 against
0.055. The limits are per scenario. The extra misuse control fails.
Each row below has 100,000 paths.

| Law | Accept | Reject | Unresolved | Mean blocks |
|---|---:|---:|---:|---:|
| Target .97, equal retained, 6% discordance | 53,219 | 0 | 46,781 | 219.52 |
| Same, 12% | 18,293 | 0 | 81,707 | 263.24 |
| Same, 12%, identical retained endpoints | 55,843 | 0 | 44,157 | 204.61 |
| Target boundary .90 | 4,632 | 923 | 94,445 | 286.85 |
| One retained boundary −.05, 12% | 3,949 | 506 | 95,545 | 291.87 |
| Target .80 | 2 | 97,388 | 2,610 | 102.47 |
| One retained loss .10 | 20 | 42,643 | 57,337 | 242.38 |
| Secondary .10 margin, equal, 6% | 97,682 | 0 | 2,318 | 109.77 |
| Secondary .10 margin, equal, 12% | 94,387 | 0 | 5,613 | 144.91 |
| Invalid four copies per reset at .90 | 24,184 | 13,198 | 62,618 | 58.04 |

At .97, 32 clean successes have probability 37.73%. A fixed upper-tail
test at 100 requires 96 successes and has 81.79% power. The exact
target-only recursion averages 82.48 blocks at .97 and 48.59 at .99.
Those figures exclude retention and diagnostics. All 32 successes give
a one-sided lower limit of `0.05^(1/32) ≈ 0.9106`. A 31/32 path cannot
certify .90 at that fixed look. The prior [sender](../../experiments/results/lift-sender-2026-12-14/README.md)
failed its zero-violation contract. The separate rate question stays
unresolved at 31/32. A failure to certify alone is no evidence of inferiority.

The [post-study diagnostic](monitor-attribution.json) explains part of
the power loss. At 12% disagreement the monitor stopped 54,814 good paths.
The target alone flagged first on 54,377. Rare failures naturally produce
few switches. Only 2,674 held paths would eventually cross all four positive
thresholds before a negative crossing. Even crediting those paths would give
20.967% acceptance. At 6% the analogous figure is 65.802%. No stopped
path was reclassified. Requiring unique block identifiers detects disclosed
copies. The 24.184% false acceptance under concealed repetition shows why
the monitor cannot certify independence. Unknown sessions require a fresh
blocked design. A new seed label cannot make correlated resets independent.

## Comparators, cost and remaining evidence

[STEP](https://arxiv.org/abs/2503.10966),
[N-SCORE](https://arxiv.org/abs/2603.13616) and
[AnyRank](https://arxiv.org/abs/2610.14603) motivate a sequential
control. [The installed controls](relative.json) used separate pinned
packages. On 100,000 independent equal-policy Bernoulli pairs of streams,
with a first crossing by 100, counts were 4,922 for native STEP, 2,482 for
N-SCORE and 2,305 for the two-direction tied-ranking screen. The latter
two calculations use a vectorized recurrence checked against native
paths and the first graphical rejection rule. The identical alternating
control stayed tied. The current N-SCORE 0.1.4 results do not replace the
[older audit](../../experiments/results/sequential-audit-2026-12-13/README.md).
These relative interfaces supply no tested joint absolute-plus-retention
procedure. A2 remains unqualified for this question. Ranking or a silent
shift test is insufficient.

[Prediction-powered inference](https://arxiv.org/abs/2301.09633) and
[prediction-powered e-values](https://proceedings.mlr.press/v267/csillag25a.html)
motivate retaining the correction from fresh labels. This small fixed
frame admits exact inversion. [Without-replacement confidence sequences](https://arxiv.org/abs/2006.04347)
would address adaptive subset sizes. Here the subset size is fixed.
The deterministic bounds already beat this design on demand.

[Command receipts](runs.json) and [cost ledger](costs.json) distinguish
observed worker time from replay demand. The pilot and development capture
took 70.29 and 399.21 elapsed seconds inside the producer. Worker CPU time
was 153.80 and 1,891.67 seconds, for 8,704 simulated seconds in total.
Cases share reference trajectories. The sums in the arm table charge
recorded candidate rows on demand, including failed lifts. They are not
additional runs. Setup is included in each row. The
[cost screen](../../COST_TARGET.md) rules out halving checks even against
A0 because at least 92 of 120 must be measured. Complete owner cost remains
unknown. There was no new purchase or hardware use. No owner was enrolled.

## Reproduce the tables

Use a full public clone at the commit containing this report, Python 3.12,
Git and uv. The script builds isolated installed environments and retrieves
the pinned comparison source. Allow access to public dependencies or use
cached packages and set `NISAYON_ANYRANK_GIT` to a local copy containing
the recorded commit.

```sh
bash experiments/fixed_weight/replicate.sh
```

This regenerates the statistical tables, checks the 68 mutation reports,
checks the finite ledger, certificate, diagnostic and comparator controls
and checks the public inventory. It uses the [pilot](pilot/rows.jsonl.gz)
and [development](development/rows.jsonl.gz) records. A [second calculation](crosscheck.json) from the heights reproduces
every earliest forced decision. It checks both sides of 183,000 integer
thresholds used by the accelerated simulation. A separate live
simulation would require the pinned policy and installed producer. The
archives retain all height outcomes, assignments, per-run timing and trace
digests. They contain neither the checkpoint nor full robot trajectories.
The [commands](COMMANDS.md) give the capture and test routes.

For a quick local check and the individual mutation witnesses use

```sh
uv run --frozen --no-editable --extra records python -I -m nisayon.verification verify
uv run --frozen --no-editable --extra records python -I -m nisayon.verification mutate
```

Reproduction binds the supplied records to the trusted checkout.
It does not authenticate custody, sensor truth or independence.
Keep the existing confirmation rule. The next external input remains
[one permitted corrected placement](../decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner)
with independent bounds through the next operation, matched
[owner costs](../../OWNER_COMPARISON.md) and a separate untouched incident.
The request remains unsent.
