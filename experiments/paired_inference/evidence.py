"""Reconstruct the N115 forward changes from the public post-step measurements."""

import gzip
import json
from pathlib import Path

from nisayon.engine.io import decode_json, file_digest

HERE = Path("docs/reviews/paired-2026-12-15")
OLD = Path("docs/reviews/verification-2026-12-15")
FACTORS = ("calibration", "timing", "observation", "normalization", "reset")
CHANGES = [f"{f}-{d}" for f in FACTORS for d in (1, 2, 3)]


def reconstruct():
    protocol = decode_json((HERE / "protocol.json").read_bytes())
    archive = OLD / "development/rows.jsonl.gz"
    if file_digest(archive) != protocol["n115_data_sha256"]:
        raise ValueError("development archive changed")
    posted = decode_json((OLD / "frame.json").read_bytes())
    matched = {}
    with gzip.open(archive) as source:
        for line in source:
            row = decode_json(line)
            h = row["heights"]
            if len(h) != 80 or (key := (row["block"], row["case"])) in matched:
                raise ValueError("incomplete or duplicate run")
            matched[key] = (
                row["seed"],
                row["initial"],
                [h[-1] > 0.84, max(h[:50]) > 0.84, max(h) > 0.86, min(h[-5:]) > 0.84],
            )
    if len(matched) != 2040:
        raise ValueError("wrong number of runs")
    cases = []
    for name in CHANGES:
        pairs = []
        for i in range(8, 128):
            seed, start, ref = matched[i, "base"]
            other, init, trial = matched[i, name]
            if (seed, start) != (other, init):
                raise ValueError("unmatched initial state")
            pairs.append((ref, trial))
        before = [sum(x[j] for x, _ in pairs) for j in range(4)]
        after = [sum(x[j] for _, x in pairs) for j in range(4)]
        delta = [b - a for a, b in zip(before, after, strict=True)]
        discord = [sum(a[j] != b[j] for a, b in pairs) for j in range(4)]
        if discord != posted["development_disagreements"][name]:
            raise ValueError("raw discordance differs from published table")
        good = after[0] >= 108 and min(delta[1:]) >= -6
        if good != (next(c["truth"] for c in posted["cases"] if c["case"] == name) == "accept"):
            raise ValueError("finite decision mismatch")
        # Over all random permutations: expected discordance count = A + B - 2 AB / n.
        perm = [120 * (a + b) - 2 * a * b for a, b in zip(before[1:], after[1:], strict=True)]
        cases.append(
            dict(
                change=name,
                finite_accept=good,
                high=max(discord[1:]) * 100 > 6 * 120,
                after=after,
                delta=delta,
                discordant=discord[1:],
                irreducible_at_fixed_margins=list(map(abs, delta[1:])),
                random_pair_expected_count=[x / 120 for x in perm],
                matched_lower=[x * 120 < y for x, y in zip(discord[1:], perm, strict=True)],
            )
        )
    return dict(
        sha256=protocol["n115_data_sha256"],
        blocks=120,
        reference=before,
        high=sum(r["high"] for r in cases),
        finite_accept=sum(r["finite_accept"] for r in cases),
        high_and_pass=sum(r["high"] and r["finite_accept"] for r in cases),
        unavoidable_high=sum(max(r["irreducible_at_fixed_margins"]) * 100 > 6 * 120 for r in cases),
        lower_than_random=sum(sum(r["matched_lower"]) for r in cases),
        cases=cases,
    )


if __name__ == "__main__":
    print(json.dumps(reconstruct(), sort_keys=True, indent=2))
