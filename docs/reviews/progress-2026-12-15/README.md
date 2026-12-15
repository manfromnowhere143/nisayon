# Reading the evidence map

**15 December 2026.** The [map](evidence.svg) links each investigation to a
specific unanswered question. The rows come from separate experiments.
[The full workstream index](../../STATE_OF_NISAYON.md) includes native
LongWAM execution, the laboratory, Ricci controls, EDPI, calibration,
external engineering and the scopes of the software releases.

| Question | Source and limit |
|---|---|
| Did a learned policy transfer? | [A1](../../experiments/results/a1-runtime-001/README.md) completed one task against a requirement of eight in ten. [B2](../../experiments/results/b2-semantic-transfer-001/README.md) repaired a different policy on one runtime. |
| Did the next operation work? | [Two slider changes](../../experiments/results/succession-2026-12-13/README.md) advanced. In a separate [G1 confirmation](../../experiments/results/contact-transition-2026-12-14/README.md), contact remained after placement. |
| Could one reading resolve the outcome? | At ±1 ms, a sample at 5 ms was ambiguous and one at 7 ms distinguished the histories for the [simulated recorder](../../experiments/results/g1-observation-2026-12-14/README.md) under its specified clock law. |
| Were the unobserved labels safe to keep? | [N115](../verification-2026-12-15/README.md) found six unobserved early losses in the archive. A seventh was already visible in the required block. |
| Can we infer future performance? | [N116](../paired-2026-12-15/README.md) measured operating characteristics under specified laws. Real reset independence needs its own evidence. |
| What would change an external decision? | The [UR5 tracker readings](../decision-2026-12-15/EXTERNAL.md) precede compensation. The [workflow comparison](../../OWNER_COMPARISON.md) still needs an owner. |

## Paired lifts

Read the tiles in [the Lift plot](probe.svg) down each column from left
to right. The [recorded order](../verification-2026-12-15/frame.json)
starts with the mandatory 32. The figure moves that whole block to the
right to keep all 88 archive resets together. The first eight archive
blocks were 18, 76, 64, 69, 22, 88, 92 and 58. Seven succeeded early
in both versions. On one reset both missed the early requirement.

| Part of panel | Both early | Neither early | Lost early lift | Gained early lift |
|---|---:|---:|---:|---:|
| Eight sampled | 7 | 1 | 0 | 0 |
| Other 80 | 68 | 6 | 6 | 0 |
| Required 32 | 26 | 5 | 1 | 0 |
| All 120 | 101 | 12 | 7 | 0 |

The six unobserved losses were blocks 83, 55, 36, 37, 41 and 84 in
inspection order. The seventh was block 100. For each matched start
and seed the plot uses the first 50 post-step heights in the
[public capture](../verification-2026-12-15/development/rows.jsonl.gz).
The predicate is strictly greater than 0.84 m at least once. Compare
`base` with `normalization-1`. The [procedure](../../../src/nisayon/verification/frame.py)
also checked three other endpoints.

## Rate decisions

[The plot](rates.svg) shows the four good-change models in the
[operating table](../paired-2026-12-15/paths.json). Each row uses 100,000
paths. The target success probability is 0.97 and all three true retained
differences are zero. The shared case copies the retained endpoint within
each independent pair. It does not repeat pairs. The red line marks 80%
correct. Holds and false rejections count against that requirement.
The unresolved fraction omits false rejections, so it need not equal
one minus the accepted fraction.

The fixed rule waits for 300 pairs unless a monitor intervenes. Forced
stopping checks for a determined terminal vote every ten pairs. The group
rule tests at 100, 200 and 300. Betting can stop after any pair. All
methods include monitor holds. The last column divides total pairs
consumed across **all** paths by the number of correct decisions. This
can exceed 300. The [full comparison](../paired-2026-12-15/README.md#comparing-the-procedures-at-300-pairs)
also includes harmful changes, boundary tests and an invalid reset control.

## How close was the fixed test to a limit?

The [upper bounds](ceilings.svg) use the [analytical follow-up](../paired-limits-2026-12-15/README.md)
to N116. The dots are observed frequencies. The vertical marks bound
the true probability of approval for any test that controls the same
composite null using only those 300 independent pairs. Each bound rounds
up to a thousandth of a percentage point. The space between the dot and
the mark does not establish that a better test exists.

| Retained disagreement | Necessary pairs for 80% under the independent law | Sufficient example for a good change |
|---|---:|---:|
| 6% | 247 | 290 |
| 12% | 454 | 520 |
| 18% | 668 | 750 |

The [additional sizes](../paired-limits-2026-12-15/bounds.json) were
examined after N116. Only the 750 calculation also covers the harmful
models. The [original planning grid](../paired-2026-12-15/protocol.json)
determined the earlier examples of 300, 600 and 900. Neither grid gives
the minimum or a physical deployment budget.

## Verify the plots

From the repository root with Python 3.12, run

```sh
python3 docs/reviews/progress-2026-12-15/figures.py --check
```

The [script](figures.py) checks the archive digest against N116, matches
the starts, rebuilds the three plots in memory and compares their bytes.
Without `--check` it writes the three quantitative SVG files. The overview is an authored
summary of the linked source records. To recompute the statistical tables,
use the [research replay commands](../../../README.md#replay-the-fixed-panel-and-paired-tests).
