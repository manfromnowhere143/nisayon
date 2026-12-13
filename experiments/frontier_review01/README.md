# Exact controls for sequential evidence

These are exposed development controls for the
[13 December review](../../docs/engineering/ENGINE_REVIEW_2026-12-13.md), not a
preregistered comparison or independent pilot. They add no runtime API or
dependency and do not change Nisayon's fixed confirmation rules.

Run from the pinned source checkout, using an output path that does not exist:

```sh
uv sync --frozen
uv run --frozen python experiments/frontier_review01/audit.py \
  --out .nisayon/frontier-review-reproduction.json
```

The output must match the retained
[boundary audit](../../docs/reviews/engine-review-2026-12-13/boundary-audit.json)
byte for byte. It binds the audit script by SHA256 and retains exact rational
probabilities; the decimals below are rounded displays.

| Independent fair trials | Fixed endpoint exact test | Same test inspected at every prefix | Mixture crossing at any prefix |
| --- | ---: | ---: | ---: |
| 20 | 0.04138947 | 0.10661697 | 0.02240753 |
| 40 | 0.03847731 | 0.15350885 | 0.02705333 |
| 100 | 0.03520020 | 0.22731491 | 0.03107056 |

All columns are probabilities of falsely rejecting the fair-coin null. The
nominal level is 0.05. An absorbing path-count recurrence computes the first
crossing exactly. A separately structured full-path traversal agrees for both
sequential procedures at horizons one through twelve. Both use the same
rejection predicate, so this is not independent validation of that predicate.

The mixture is the exact Beta(1/2,1/2) likelihood-ratio mixture with threshold
20. Its martingale argument needs the declared null sampling law. This finite
audit measures no power, optimal allocation, complete cost or robot reliability.

Two additional controls show that session-confounded observations cannot identify
the better policy over the declared two-session population, and that relative
optimality does not satisfy an absolute requirement. The latter calls the
existing finite predictive engine. Nisayon's earlier
[N-SCORE audit](../../docs/experiments/results/sequential-confirmation-001/README.md)
already qualifies a different implementation error; these controls do not replace
or claim novelty over that work.
