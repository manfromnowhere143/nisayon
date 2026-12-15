"""Post-study attribution of unresolved outcomes. No replacement rule or threshold search."""

import argparse
import json
from collections import Counter

import numpy as np

from nisayon.engine.io import canonical_bytes
from nisayon.verification.__main__ import ROOT
from nisayon.verification.operating import (
    CAP,
    PATHS,
    SEED,
    _flag,
    _hit,
    _sum,
    bounds,
    designs,
    vector,
)


def diagnostic(index, loss, p, q):
    # Same stream and batch size as the registered operating table.
    rng = np.random.default_rng(np.random.SeedSequence([SEED, index]))
    counts = Counter()
    a, b, plus, minus = bounds(loss)
    t = np.arange(1, CAP + 1)
    for start in range(0, PATHS, 2500):
        size = min(2500, PATHS - start)
        target = rng.random((size, CAP)) < p
        ds = []
        for _ in range(3):
            u = rng.random((size, CAP))
            ds.append((u < q / 2).astype(np.int8) - (u > 1 - q / 2).astype(np.int8))
        accepted, rejected, _, flag = vector(target, ds, loss)
        s = _sum(target)
        pos = _hit(s >= a)
        neg = _hit(t - s >= b)
        target_flag = _flag(target)
        retention_flag = np.full(size, CAP + 1)
        for d in ds:
            discord = _sum(d != 0)
            wins = _sum(d == 1)
            pos = np.maximum(pos, _hit(wins >= plus[t, discord]))
            neg = np.minimum(neg, _hit(discord - wins >= minus[t, discord]))
            retention_flag = np.minimum(retention_flag, _flag(d != 0))
        counts.update(
            accepted=int(accepted.sum()),
            rejected=int(rejected.sum()),
            held=int(flag.sum()),
            first_target_only=int((flag & (target_flag < retention_flag)).sum()),
            first_retention_only=int((flag & (retention_flag < target_flag)).sum()),
            simultaneous=int((flag & (retention_flag == target_flag)).sum()),
            held_with_eventual_all_crossings_before_veto=int((flag & (pos < neg)).sum()),
            no_boundary_before_cap=int((~flag & ~accepted & ~rejected).sum()),
        )
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    original = json.loads((ROOT / "operating.json").read_bytes())["scenarios"]
    results = {}
    for i, (name, loss, p, q, *_) in enumerate(designs()):
        if name not in {"good-5pp-q6", "good-5pp-q12"}:
            continue
        result = diagnostic(i, loss, p, q)
        expected = original[i]
        if (name, result["held"], result["accepted"], result["rejected"]) != (
            expected["name"],
            expected["monitor_holds"],
            expected["accept"],
            expected["reject"],
        ):
            raise ArithmeticError("could not reconstruct registered streams")
        results[name] = result
    path = ROOT / "monitor-attribution.json"
    data = canonical_bytes(results) + b"\n"
    if args.write:
        with path.open("xb") as f:
            f.write(data)
    elif data != path.read_bytes():
        raise ValueError("attribution changed")
    print(results)


if __name__ == "__main__":
    main()
