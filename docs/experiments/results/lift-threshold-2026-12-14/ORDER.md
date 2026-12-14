# When does one reading stop being enough to choose a sender?

I gave the sender a possibly inaccurate copy of the first number in
the policy's first command. It could choose a setting once, before
that setting could change the motion. How accurate did the copy have
to be for the sender to meet the requirements on every recorded reset?

**The answer changed when I allowed an intermediate setting.** The
first conflict moved from about 0.00473 to 0.04667 normalized command
units. At the second boundary, five possible resets give the same
reading. Every setting violates at least one requirement on that set.

| Allowed threshold | First impossible error radius, inclusive | Evidence |
| --- | ---: | --- |
| Only 0 or 2 | 635409/134217728 | Earlier transfer panel, both paths checked for each of 32 resets |
| Any finite binary64 value in [0, 2] | 12526887/268435456 | New 71-trial direct check after search and endpoint repeats |

The ratio is 9.86. This is a comparison of two decision problems on
the same exposed cases. I changed no sensor. I did not measure noise,
train a selector or test a learned correction on unseen conditions.
The two calculations use different installation records. The 32
baseline trajectories agreed exactly. The new calculation can be
checked without the earlier installation or any earlier task label.

## Check the answer

From the source root with uv and Python 3.12 or 3.13, run

```sh
D=docs/experiments/results/lift-threshold-2026-12-14
M=examples.qualification.lift_threshold
B="$D/observation.nisayon.zip"
H=cd8ad0d072a398195e8f611555d0db11fb81119feb271c85b80ae4921bf2512e
uv run --frozen python -m "$M.decision" "$B" --sha256 "$H"
uv run --frozen python -m "$M.decision" "$B" --sha256 "$H" --reading 0.2 --error 0.04
```

The [short calculation](../../../../examples/qualification/lift_threshold/decision.py) checks the
pinned [packet](observation.nisayon.zip) and uses the direct process
alone. It ignores the saved verdict, search and historical records.
Use these arguments to inspect individual decisions.

| Reading | Closed error radius | Result |
| --- | --- | --- |
| 0.2 | 0.04 | A common setting for 220011, 220019 and 220026 |
| 0.335 | 0.132 | Unresolved. The direct trials lack a common witness or a complete exclusion for 220000 and 220026 |
| 1 | 0 | Incompatible with every reset |
| 42922881/268435456 | 12526887/268435456 | No common setting for the five possible resets |

Inputs are exact fractions or exact decimals. Use the fractions
for the collision. The rounded strings `0.15990019217133522` and
`0.04666629061102867` exclude both extreme resets and give a
different answer. Acceptance cannot depend on display precision.

To check the earlier two choices and then the complete acquisition,
including the order in which I requested new trajectories, run

```sh
uv run --frozen python -m "$M.routing"
uv run --frozen python -m "$M.observation" "$B" --sha256 "$H"
```

## What the measurement can change

Use the [frozen sender and task](README.md). The unperturbed proposal
continues to drive the controller. Only the copy used to choose a
threshold has additive error. If the first normalized coordinate is
`x` and the copy is `z`, assume `|z − x| ≤ e`. The sender sees only
`z`. It has no seed, later data or extra time. Once chosen, the
threshold stays fixed. Errors can vary arbitrarily across resets.

Each reset must finish the lift by call 60, with no more calls or
updates than always sending. Total updates must fall. Reset 220026
alone missed at zero. Any repair must hold at least one input or it
would produce the same miss. Thus the strict total saving follows
when all per-reset requirements hold here.

### Why moving a single cutoff cannot fix the delays

For the two endpoint settings, 19 resets require zero, one requires
two, and 12 allow either. The reader checks that zero really sends
every time on these recorded paths. An unchanged consecutive proposal
could invalidate that equivalence elsewhere.

| Reset | First coordinate, rounded | At 0 | At 2 | Required |
| --- | ---: | --- | --- | ---: |
| 220019 | 0.197098 | 46 calls | 48 calls | 0 |
| 220026 | 0.206566 | Miss | 41 calls | 2 |
| 220029 | 0.595987 | 47 calls | Miss | 0 |

This is a different triple from the [fixed-setting proof](TRIPLE.md).
Even with exact readings, a monotone probability of choosing 2 cannot
follow the order 0, 2, 0. If its middle probability is `p`, the
middle violation rate is `1 − p` and at least one outside violation
rate is at least `p`. The least possible worst-reset rate is 1/2,
attained by a fair coin for the per-reset test. That coin does not
pass qualification.

Requiring all 32 completions forces probability one at 220026 and
zero at 220029. Monotonicity then forces setting 2 at every smaller
coordinate. Three lifts there must finish late. Resets 220017, 220019
and 220031 take two, two and one extra calls respectively. Choosing 0
above the pivot attains that lower bound. A separate script checks
all 33 cut positions in both directions, including constant choices.

Without monotonicity, opposite forced choices can coexist only while
their observation intervals are disjoint. The closest opposite pair
is 220019 and 220026. Half the exact distance gives the first row of
the table. A reset that can use either choice adds no constraint.

### Why the larger boundary is exact

I fixed the [follow-up question](OBSERVATION.md) before new paths.
The old panel showed an untested range on the closest pair. I allowed
every threshold, keeping the same proposed measurement. A common
setting `d = 0.023789018392562866` now works on four resets.

| Reset | Always send, calls / updates | Direct at d, calls / updates |
| --- | ---: | ---: |
| 220017 | 41 / 41 | 40 / 36 |
| 220011 | 53 / 53 | 53 / 47 |
| 220019 | 46 / 46 | 46 / 43 |
| 220026 | Miss / 60 | 40 / 38 |

Let `a` be the first coordinate on 220026 and let
`R = 12526887/268435456`. For every error bound **strictly below R**,
choose `d` when `|z − a| < R` and zero otherwise. The missed reset
always gets `d`. Any other reset that can get `d` must have a true
coordinate less than `2R` from `a`, by the triangle inequality.
The table lists exactly those four possibilities. Every other reset
can use zero. This constructs one rule for every reading in the
declared range, using just two settings after all. It is a witness
constructed on the exposed panel.

At **equality**, the midpoint between 220031 and 220026 is compatible
with both and the three resets in between. The direct trials supply
35 violating intervals covering the entire binary64 threshold range.
The failures used in this cover come from 220017, 220026 and 220031.
Every choice at this reading fails somewhere. Randomization cannot
guarantee zero violations either. Larger error bounds keep the same
witness.

The [ordinary script](../../../../examples/qualification/lift_threshold/ordinary.py) uses
half-open integer intervals. It checks the 32 current always-send
paths at zero and the direct settings. The short calculation tests
the midpoint of each consecutive block in increasing half-width order.
Every compatible set is consecutive and can share its midpoint. The
script found a common directly observed setting for **360 blocks**
before the first complete exclusion. Unknown blocks would prevent an
exact conclusion if they occurred at a smaller radius. Both methods
agree. The mathematical certificate assumes deterministic dynamics,
valid captures, a complete reset and no other effect of the decision.
Changing the policy input itself would require another experiment.

## Information in an ideal choice

This optional calculation concerns the earlier two endpoints only.
Give each exposed reset weight 1/32. For a hypothetical selector that
knows the reset, how little mutual information between reset and
action is consistent with zero violations?

If the choice is deterministic, the mass on 2 can be any multiple of
1/32 from 1/32 through 13/32. The minimum binary entropy is
`h₂(1/32) = 0.200622` bits. With randomization let `q` be the overall
probability of choosing 2. Average divergence from the marginal has
a forced contribution of
`[−19 log₂(1−q) − log₂(q)] / 32`. Free rows contribute at least zero.
The forced term is smallest at `q = 1/20`. Giving every free row
that probability attains it, yielding `(20/32) h₂(1/20) = 0.178998`
bits. The [tests](../../../../tests/engine/test_lift_routing.py) check all 4,096
deterministic assignments and construct the randomized joint table.

These are averages under invented equal weights. They give neither
the size of a packet nor a realizable sensor precision. I used the
[standard information inequality](https://ocw.mit.edu/courses/6-441-information-theory-spring-2016/184197ca5d5418da2415d37e929860b9_MIT6_441S16_chapter_2.pdf).
[Order constraints](https://www.jstatsoft.org/article/view/v032i05)
and [intersecting uncertainty neighborhoods](https://proceedings.neurips.cc/paper/2019/file/02bf86214e264535e3412283e817deaa-Paper.pdf#page=4)
are established ideas. The measured question here is which sender
choices survive actual changes to the simulated motion.

## Cost and limits

The [acquisition record](OBSERVATION.md) preserves a setup failure
before any trial. After restoring a source install, the workspace
package record differed. I used historical paths to order the search,
then required all consequential observations again under one install.

| Phase | Episodes | Policy calls | Wall seconds including setup |
| --- | ---: | ---: | ---: |
| Search | 7 | 347 | 12.119 |
| Upper endpoints, separate process | 7 | 347 | 11.091 |
| Direct calculation, new process | 71 | 3,590 | 47.617 |
| Total | 85 | 4,284 | 70.827 |

All 85 finished. The direct process used 32 controls, four positive
checks and 35 checks of the exclusion. Process CPU summed to 93.375 s.
Setup of 7.994 s and resets of 20.833 s are already inside wall time.
These counts are additional to the original 488. They exclude the
failed setup, environment rebuild, export, separate review and human
effort. There is no measured advantage over an ordinary monitor.
No physical acquisition, independent owner comparison, target timing
or generalization to another reset is established. See the
[installation and reproduction steps](../../../../examples/qualification/lift_threshold/README.md).
