"""Separate arithmetic check of fixed outcomes and integer decision arrays. No optimization."""

import gzip
import json
from pathlib import Path

import numpy as np

from nisayon.verification.operating import bounds

if not __debug__:
    raise RuntimeError("Enable assertions for the boundary audit")
w = Path("docs/reviews/verification-2026-12-15")
frame = json.loads((w / "frame.json").read_bytes())
with gzip.open(w / "development/rows.jsonl.gz") as stream:
    rows = [json.loads(line) for line in stream]
state = {(r["block"], r["case"]): np.array(r["heights"]) for r in rows}
assert len(rows) == len(state) == 2040


def score(arm, z):
    m = np.stack([state[i, arm] for i in frame["order"]])
    assert m.shape == (120, 80)
    return np.array(
        [
            m[:, 79] > z,
            (m[:, :50] > 0.84).any(axis=1),
            (m > 0.86).any(axis=1),
            (m[:, 75:] > 0.84).all(axis=1),
        ],
        dtype=int,
    )


def wealth(wins, m, n, tie, h):
    return (tie + h * 100) ** wins * (tie - h * 100) ** (m - wins) * tie ** (n - m)


output = {}
for case in frame["cases"]:
    key = case["case"]
    version = key.removesuffix("-reverse")
    is_score = key.startswith("scoring-")
    left = version if key.endswith("-reverse") else "base"
    right = "base" if key.endswith("-reverse") or is_score else version
    z = [0.842, 0.85, 0.88][int(key[-1]) - 1] if is_score else 0.84

    a, b = score(left, 0.84), score(right, z)
    assert np.all(a.sum(axis=1) == case["reference"]) and np.all(b.sum(axis=1) == case["candidate"])
    required = a.sum(axis=1) - 6
    required[0] = 108
    cumulative = np.cumsum(b, axis=1)
    possible = (cumulative + np.arange(119, -1, -1) >= required[:, None]).all(axis=0)
    passed = (cumulative >= required[:, None]).all(axis=0)
    first = int(np.flatnonzero((~possible | passed) & (np.arange(120) >= 31))[0]) + 1
    verdict = "accept" if passed[-1] else "reject"
    assert verdict == case["truth"]
    assert all(
        rec["arms"]["forced"]["decision"] == verdict and rec["arms"]["forced"]["fresh"] == first
        for rec in case["declarations"].values()
    )
    output[key] = [verdict, first]
checks = 0
for loss in [5, 10]:
    a, b, p, q = bounds(loss)
    for n in range(1, 301):
        for cuts, den, fav, other, multiple in [(a, 90, 97, 27, 20), (b, 9, 18, 8, 80)]:
            k = int(cuts[n - 1])
            threshold = multiple * den**n
            assert k == n + 1 or fav**k * other ** (n - k) >= threshold
            assert k == 0 or fav ** (k - 1) * other ** (n - k + 1) < threshold
            checks += 1
        for m in range(n + 1):
            for cuts, h, sign, multiple in [(p, 55, 1, 20), (q, 45, -1, 80)]:
                boundary = multiple * 10000**n
                tie = 10000 + sign * h * loss
                k = int(cuts[n, m])

                assert k == m + 1 or wealth(k, m, n, tie, h) >= boundary
                assert k == 0 or wealth(k - 1, m, n, tie, h) < boundary
                checks += 1
print(
    json.dumps(
        dict(
            earliest_forced=output,
            exact_cuts_verified=checks,
            raw_rows=len(state),
            assignments_verified=3 * len(output),
            fresh_demand=sum(3 * r[1] for r in output.values()),
        ),
        sort_keys=True,
    )
)
