# How much does the pair of resets matter?

This is an exploratory follow-up to the [frozen study](study/index.json) on
13 December 2026. I specified this comparison after seeing those results.
I want to distinguish a useful improvement on one panel from a gain that
survives a different choice of exposed conditions.

Before collecting this follow-up, I fixed the union of all 28 non-sentinel
velocities in the original fixed and live panels, plus 50 mm/s. Preserve
the other velocities for future experiments. Run each of the six complete
configurations once at each velocity in increasing order and in the original
artifact order. Use the same simulator, reset and checks. Stop on a missing
or invalid measurement. No retry or draw selection. Preserve all 174 returned
trajectories, timings and costs. Compare their digests with the earlier
readings wherever the same reset and configuration appeared. For a masked
reading compare only after withholding the identical field in a copy.
Disagreement blocks interpretation.

For each proposal fix its actual parent from the study. Reuse these new
measurements across roles only in this analysis. There is no new campaign
or effective change to a historical decision. Check the unchanged requirements
on each velocity and then on **every** panel containing the sentinel and an
unordered pair of other velocities. There are 378 such panels per proposal.
Count panels that pass the original rule and those that would pass if only the
peak limit moved from the root to the parent. Keep every other requirement
unchanged. Check the enumeration against the exact number of pairs of passing
conditions when the sentinel passes. Report the range of paired error
reductions and all failed conditions. A single failure refutes uniform
improvement on this exposed set.

These counts are deterministic sensitivity results. Overlapping panels
supply neither independent trials nor a future frequency. A complete
repeat of the fifth artifact cannot fill the missing value in the original
record. The admissible head and the separate confirmation remain unchanged.

## Outcome

I [fixed the comparison](https://github.com/manfromnowhere143/nisayon/commit/645ffd77c7077e40502f67469e8bdcc002df5f4b)
before these 174 additional executions. Every configuration finished on every
velocity. Reapplying the original observation masks reproduced all 315 previous
trajectory digests, including repeated roles. The [new readings](panels/trials.json.gz)
yielded the following [results](panels/results.json).

| Proposal | Error reduction across 29 resets, mm | Passing resets | Passing panels of 378 | Passing with a moving peak limit |
|---|---:|---:|---:|---:|
| 140 / 10, 1 ms | 3.233–3.273 | 29 | 378 | 378 |
| 150 / 10, 2 ms | 1.445–1.488 | 29 | 378 | 378 |
| 160 / 10, 2 ms | 1.330–1.378 | 0 | 0 | 378 |
| 180 / 5, 1 ms | 1.497–1.599 | 0 | 0 | 0 |
| 152 / 10, 1 ms | 0.237–0.266 | 25 | 276 | 276 |

For proposal 5, the complete repeat met the minimum on both original pairs.
It fell short on −37, 154, 174 and 194 mm/s. With the sentinel passing,
24 other passing conditions give 24 × 23 / 2 = 276 passing pairs. The
remaining 102 include at least one failure. Neither original panel covered
any of the four failures for this artifact. Their missing readings stay
missing. Neither the follow-up nor any selected pair advances the campaign.

**One comparison depends on less than a micrometre.** At 174 mm/s the error
reduction was 0.2499000701 mm against a 0.250 mm requirement. A separate
[standard-library calculation](panels/crosscheck.py.txt) repeated the counts
from position and velocity channels. After seeing this boundary I also
checked the effect of rounding the gain to three decimals in mm before
comparison. That would [pass 300 panels](panels/counts.json), 24 too many.
Make the decision on the measured values before formatting the report.
Numerical resolution in this simulator establishes no physical accuracy.

The [execution receipt](panels/execution.json) records 1.557 s inside capture,
3.339 s process CPU and 0.193 s of resets inside that cost. The outer command
took 1.640 s. Review took 2.34 s including the original study check. A further
command replay took 1.064 s and matched all 435,000 available output values.
The 1,890 comparisons reuse those 174 trajectories. They do not represent
1,890 newly acquired panels. This follow-up is separate from the original
timings and supplies no new confirmation or population inference.

## Reproduce

From the repository root, verify the exact frame and its [index](panels/index.json).

```sh
uv run --frozen python examples/qualification/succession/panels.py docs/experiments/results/succession-2026-12-13/panels --review 0023e9c52d60fbab9812ac01309efb3d790d32cf38ed4b6d23ca556f7bc6204c
python3 -I -S docs/experiments/results/succession-2026-12-13/panels/crosscheck.py.txt
```

The first command verifies the earlier study, checks the new trajectories and
prints the recomputed figures. The second reads the pinned trajectories
directly and checks only the arithmetic. For new execution use a new directory
and retain the resulting digest.

```sh
uv run --frozen --group native python examples/qualification/succession/panels.py artifacts/slider-pairs --capture
```

To repeat the optional physics check from the same directory, run

```sh
PYTHONPATH=examples/qualification/succession uv run --frozen --group native python - <<'PY'
import gzip, json
from replay_physics import plant, reproduce
system = plant()
with gzip.open("docs/experiments/results/succession-2026-12-13/panels/trials.json.gz") as stream:
    rows = [json.loads(line) for line in stream]
assert len(rows) == 174
for row in rows:
    assert reproduce(system, row["mm_s"], row["trace"]) == 0
print(len(rows) * 500 * 5, "available outputs matched")
PY
```
