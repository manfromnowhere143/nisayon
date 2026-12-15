"""Finite-horizon operating characteristics. Run with the locked simulation extra."""

from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from functools import lru_cache

import numpy as np
from scipy.stats import beta, binom

from .rate import CAP, LOOKS, factors, run

PATHS = 100_000
SEED = 1152026


def upper(count, n=PATHS):
    return 1.0 if count == n else float(beta.ppf(0.95, count + 1, n - count))


def _least(n, holds):
    lo, hi = 0, n + 1
    while lo < hi:
        m = (lo + hi) // 2
        if holds(m):
            hi = m
        else:
            lo = m + 1
    return lo


def _thresholds(n, power, boundary):
    # For m discordant pairs, the favorable count is increasing in wealth.
    low, tie, high = power
    return np.array(
        [
            _least(m, lambda k, m=m: high[k] * low[m - k] * tie[n - m] >= boundary)
            for m in range(n + 1)
        ],
        dtype=np.int16,
    )


@lru_cache
def bounds(loss):
    pos, neg = factors(loss)

    def powers(a):
        return [[x**i for i in range(CAP + 1)] for x in a]

    plus, minus = powers(pos), powers(neg[::-1])
    p = np.full((CAP + 1, CAP + 1), CAP + 1, dtype=np.int16)
    q = p.copy()
    for n in range(1, CAP + 1):
        p[n, : n + 1] = _thresholds(n, plus, 20 * 400**n)
        q[n, : n + 1] = _thresholds(n, minus, 80 * 400**n)
    a = np.array(
        [_least(n, lambda k, n=n: 97**k * 27 ** (n - k) >= 20 * 90**n) for n in range(1, CAP + 1)]
    )
    b = np.array(
        [_least(n, lambda f, n=n: 8 ** (n - f) * 18**f >= 80 * 9**n) for n in range(1, CAP + 1)]
    )
    return a, b, p, q


def fixed(n):
    # Exact binomial inversion at the one-sided boundary.
    tail = 0
    for k in range(n, -1, -1):
        tail += math.comb(n, k) * 9**k
        if tail * 20 > 10**n:
            return k + 1
    raise AssertionError


def target_table():
    a, b, *_ = bounds(5)
    results = []
    for p in (0.8, 0.9, 0.91, 0.95, 0.97, 0.99, 1.0):
        # Exact rational first-passage probabilities with denominator 100**n.
        v = [1]
        counts = [0, 0, 0]
        z = round(100 * p)
        for n in range(1, CAP + 1):
            counts = [x * 100 for x in counts]
            counts[2] += sum(v) * 100
            v = [(x * (100 - z) + y * z) for x, y in zip(v + [0], [0] + v, strict=True)]
            for k in range(n + 1):
                if k >= a[n - 1] or n - k >= b[n - 1]:
                    counts[int(n - k >= b[n - 1])] += v[k]
                    v[k] = 0
        assert sum(counts[:2]) + sum(v) == 100**CAP
        accept, reject, et = [float(Fraction(x, 100**CAP)) for x in counts]
        results.append(
            dict(
                p=p,
                clean32=p**32,
                fixed100=float(binom.sf(fixed(100) - 1, 100, p)),
                target_accept=accept,
                target_reject=reject,
                unresolved=sum(v) / 100**CAP,
                mean_blocks=et,
            )
        )
    return results


def _hit(mask):
    first = mask.argmax(axis=1)
    return np.where(mask[np.arange(len(first)), first], first + 1, CAP + 1)


def _sum(values):
    return np.cumsum(values, axis=1, dtype=np.int16)


def _flag(v):
    cumulative = _sum(v)
    switches = _sum(v[:, 1:] != v[:, :-1])
    flag = np.full(len(v), CAP + 1)
    for n in LOOKS:
        s = cumulative[:, n - 1]
        drift = 40 * np.abs(2 * cumulative[:, n // 2 - 1] - s) >= 9 * n
        serial = (s >= 8) & (n - s >= 8) & (10 * switches[:, n - 2] <= n - 1)
        flag = np.minimum(flag, np.where(drift | serial, n, CAP + 1))
    return flag


def vector(target, diffs, loss):
    a, b, plus, minus = bounds(loss)
    t = np.arange(1, CAP + 1)
    s = _sum(target)
    positive = _hit(s >= a)
    negative = _hit(t - s >= b)
    flags = _flag(target)
    for delta in diffs:
        changed = delta != 0
        m = _sum(changed)
        wins = _sum(delta == 1)
        positive = np.maximum(positive, _hit(wins >= plus[t, m]))
        negative = np.minimum(negative, _hit(m - wins >= minus[t, m]))
        flags = np.minimum(flags, _flag(changed))
    stop = np.minimum(np.minimum(positive, negative), flags)
    accept = (positive < negative) & (positive < flags)
    reject = (negative <= positive) & (negative < flags)
    return accept, reject, np.minimum(stop, CAP), (flags == stop) & (flags <= CAP)


def _crosscheck(t, ds, loss, out):
    ids = [str(i) for i in range(CAP)]
    cfg = "5" * 64
    for i in range(min(len(t), 8)):
        rows = [
            dict(
                block=k,
                configuration=cfg,
                candidate=[int(t[i, j])] + [int(d[i, j] > 0) for d in ds],
                reference=[0] + [int(d[i, j] < 0) for d in ds],
            )
            for j, k in enumerate(ids)
        ]
        answer = run(dict(blocks=ids, configuration=cfg, loss_pp=loss), rows, replay=True)
        if (
            answer["verdict"] == "accept",
            answer["verdict"] == "reject",
            answer["blocks"],
            bool(answer["flags"]),
        ) != tuple(x[i] for x in out):
            raise ArithmeticError("vectorized first stop disagrees with integer path evaluator")


def scenario(spec):
    index, name, loss, p, q, gap, kind, mode = spec
    rng = np.random.default_rng(np.random.SeedSequence([SEED, index]))
    a = r = h = 0
    stopped = np.zeros(CAP + 1, dtype=int)
    for start in range(0, PATHS, 2500):
        size = min(2500, PATHS - start)

        def uniform(size=size):
            if mode == "unblocked":
                return rng.random((size, CAP // 4)).repeat(4, axis=1)
            return rng.random((size, CAP))

        target = uniform() < p
        ds = []
        for j in range(3):
            # For a single boundary the remaining two differences are comfortably positive.
            d = gap if j == 0 or kind != "single" else q
            u = uniform()
            diff = (u < (q + d) / 2).astype(np.int8) - (u > 1 - (q - d) / 2).astype(np.int8)
            ds.append(ds[0] if mode == "shared" and j else diff)
        out = vector(target, ds, loss)
        if start == 0:
            _crosscheck(target, ds, loss, out)
        yes, no, when, flag = out
        a += int(yes.sum())
        r += int(no.sum())
        h += int(flag.sum())
        stopped += np.bincount(when, minlength=CAP + 1)
    # Boundary points belong to both directional nulls.
    checks = {}
    if p <= 0.90 or gap <= -loss / 100:
        checks["false_accept_upper"] = upper(a)
    if p >= 0.90 and gap >= -loss / 100:
        checks["false_reject_upper"] = upper(r)
    return dict(
        name=name,
        seed_index=index,
        loss_pp=loss,
        p=p,
        discordance=q,
        gap=gap,
        affected=kind,
        mode=mode,
        paths=PATHS,
        accept=a,
        reject=r,
        unresolved=PATHS - a - r,
        monitor_holds=h,
        mean_blocks=float(stopped @ np.arange(CAP + 1) / PATHS),
        stopping_counts=stopped[1:].tolist(),
        bounds=checks,
        g1=all(x <= 0.055 for x in checks.values()) if mode != "unblocked" else None,
    )


def designs():
    for loss in (5, 10):
        for q in (0.06, 0.12, 0.30):
            suffix = f"{loss}pp-q{round(q * 100)}"
            yield f"good-{suffix}", loss, 0.97, q, 0.0, "all", "iid"
            if q >= loss / 100:
                yield f"retained-boundary-{suffix}", loss, 0.99, q, -loss / 100, "single", "iid"
        yield f"absolute-boundary-{loss}pp", loss, 0.90, 0.12, 0.12, "all", "iid"
        yield f"absolute-harm-{loss}pp", loss, 0.80, 0.12, 0.0, "all", "iid"
        yield f"retained-harm-{loss}pp", loss, 0.97, 0.12, -0.10, "single", "iid"
    yield "high-target", 5, 0.99, 0.06, 0.0, "all", "iid"
    yield "common-retained-endpoints", 5, 0.97, 0.12, 0.0, "all", "shared"
    yield "perfect-coupling", 5, 0.97, 0.0, 0.0, "all", "iid"
    yield "all-boundaries", 5, 0.90, 0.12, -0.05, "all", "iid"
    yield "misuse-four-copies-per-block", 5, 0.90, 0.12, 0.12, "all", "unblocked"


def study(workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(scenario, [(i, *row) for i, row in enumerate(designs())]))
    return dict(
        seed=SEED,
        cap=CAP,
        minimum_success_fixed100=fixed(100),
        target=target_table(),
        null_limit=0.055,
        eligible=all(x["g1"] is not False for x in rows),
        unblocked_excluded="stress control deliberately counts four correlated copies as independent",
        scenarios=rows,
    )
