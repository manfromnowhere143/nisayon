"""Ordinary script comparator for already validated Lift traces. Standard library only.

Work on nonnegative IEEE encodings with a half-open end, independently of
the engine's closed intervals. This script has the same path assumptions.
It does not validate archive provenance or call any simulator.
"""

import itertools
import struct


def _key(value):
    return struct.unpack(">Q", struct.pack(">d", abs(value)))[0]


def _float(key):
    return struct.unpack(">d", struct.pack(">Q", key))[0]


END = _key(2.0) + 1


def trace(trial):
    """Return first included key, exclusive end, completion, calls, updates."""
    lo, hi = 0, END
    last = -2
    count = 0
    method = trial["mode"]
    d = 2.0 if method == "alternate" else trial["threshold"]
    rows = trial["rows"]
    for i, (q, output, bit, z, _, _) in enumerate(rows):
        send = method == "always" or i - last >= 2
        if not send:
            distances = [abs(a - b) for a, b in zip(q, rows[last][0], strict=True)]
            send = any(x > d for x in distances)
            if send:
                hi = min(hi, max(map(_key, distances)))
            else:
                lo = max(lo, max(map(_key, distances)))
        if send:
            last = i
            count += 1
        if bit is not send or struct.pack(">7d", *output) != struct.pack(">7d", *rows[last][0]):
            raise ValueError("direct sender disagrees")
        if z > 0.8 + 0.04:
            if i + 1 != len(rows):
                raise ValueError("continued after completion")
            break
    else:
        if len(rows) != 60:
            raise ValueError("truncated run")
    if not lo < hi:
        raise ValueError("empty parameter interval")
    return lo, hi, rows[-1][3] > 0.8 + 0.04, len(rows), count


def _admissible(a, b):
    return a[2] and a[3] <= b[3] and a[4] <= b[4]


def primary(records):
    baseline = {r["seed"]: trace(r) for r in records if r["mode"] == "always"}
    runs = {s: [] for s in baseline}
    for r in records:
        if r["mode"] == "cover":
            runs[r["seed"]].append(trace(r))
    starts = sorted({0, *(a[0] for group in runs.values() for a in group)})
    choices = []
    for start in starts:
        row = {}
        for seed, group in runs.items():
            (row[seed],) = (a for a in group if a[0] <= start < a[1])
        sends = sum(a[4] for a in row.values())
        if all(_admissible(a, baseline[s]) for s, a in row.items()) and sends < sum(
            b[4] for b in baseline.values()
        ):
            choices.append((sends, sum(a[3] for a in row.values()), _float(start)))
    return len(starts), len(choices), min(choices, default=None)


def exclusion(records, extra=(), *, allow_delay=False):
    """Cover each connected component by a shortest chain of overlapping intervals."""
    baseline = {r["seed"]: trace(r) for r in records if r["mode"] == "always"}
    bad = {}
    for r, prefix in itertools.chain(((r, "") for r in records), ((r, "delay-") for r in extra)):
        if r["mode"] in ("always", "endpoint"):
            continue
        a = trace(r)
        b = baseline[r["seed"]]
        if not a[2] or a[4] > b[4] or (not allow_delay and a[3] > b[3]):
            name = prefix + str(r["order"]) if r["mode"] == "cover" else f"{r['seed']}-{r['mode']}"
            bad[name] = (_float(a[0]), _float(a[1] - 1))

    gaps = []
    length = right = 0
    paths = {0: 0}
    for start, stop in sorted((_key(x), _key(y) + 1) for x, y in bad.values()):
        if stop <= right:
            # An earlier interval already contains this entire candidate.
            continue
        if start > right:
            gaps.append((_float(right), _float(start - 1)))
            length += paths[right]
            paths = {start: 0}
        cost = 1 + min(n for end, n in paths.items() if start <= end < stop)
        paths[stop] = min(paths.get(stop, cost), cost)
        right = max(right, stop)
    if right < END:
        gaps.append((_float(right), 2.0))
    return bad, gaps, length + paths[right]
