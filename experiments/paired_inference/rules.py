"""Registered decision boundaries, monitoring and deterministic curtailment."""

from __future__ import annotations

from fractions import Fraction
from functools import cache
from math import comb

import numpy as np

from nisayon.verification.operating import bounds

from .exact import paired, target

CAP = 300
LOOKS = (100, 200, 300)
NEVER = CAP + 1
FIXED = {300: Fraction(1, 20)}
GROUP = dict(zip(LOOKS, (Fraction(1, 500), Fraction(1, 125), Fraction(1, 25)), strict=True))


@cache
def monitor(n):
    """Exact permutation tails given the number of ones. Never flag constants."""
    split = np.full(n + 1, n + 1)
    runs = np.zeros(n + 1, dtype=int)
    for ones in range(1, n):
        zeros = n - ones
        total = comb(n, ones)
        mass = 0
        for i in range(max(0, ones - n // 2), ones // 2 + 1):
            mass += comb(n // 2, i) * comb(n // 2, ones - i)
            if 4800 * mass > total:
                break
            split[ones] = ones - 2 * i
        mass = 0
        for r in range(2, n + 1):
            k = r // 2
            if r % 2:
                mass += comb(ones - 1, k) * comb(zeros - 1, k - 1) + comb(zeros - 1, k) * comb(
                    ones - 1, k - 1
                )
            else:
                mass += 2 * comb(ones - 1, k - 1) * comb(zeros - 1, k - 1)
            if 2400 * mass > total:
                break
            runs[ones] = r
    return split, runs


def alarm(columns):
    first = np.full(len(columns[0]), NEVER)
    for values in columns:
        for n in LOOKS:
            split, runs = monitor(n)
            ones = values[:, :n].sum(axis=1)
            contrast = np.abs(ones - 2 * values[:, : n // 2].sum(axis=1))
            count = 1 + (values[:, 1:n] != values[:, : n - 1]).sum(axis=1)
            first = np.minimum(
                first, np.where((contrast >= split[ones]) | (count <= runs[ones]), n, NEVER)
            )
    return first


@cache
def routes(n, spend):
    pos, pc = paired(n, spend, 1)
    neg, nc = paired(n, spend / 4, -1)
    up = target(n, spend, 1)
    down = target(n, spend / 4, -1)
    if np.any(neg > pos) or up <= down:
        raise ArithmeticError("overlapping decision boundaries")
    return up, down, pos, neg, dict(absolute=[up, down], positive=pc, negative=nc)


@cache
def possible():
    """Bit 1 supports, bit 2 vetoes, bit 4 is undecided at the terminal look.

    Recurse over all possible future target bits and retained increments.
    No independence of the endpoints is needed to stop when the result is forced.
    """
    up, down, pos, neg, _ = routes(CAP, FIXED[CAP])
    counts = np.arange(CAP + 1)
    target_states = np.where(counts >= up, 1, np.where(counts <= down, 2, 4)).astype(np.uint8)
    paired_states = np.where(
        counts >= pos[:, None], 1, np.where(counts < neg[:, None], 2, 4)
    ).astype(np.uint8)
    table = {}
    for t in range(CAP, 0, -1):
        if t % 10 == 0:
            table[t] = (target_states, paired_states)
        target_states = target_states[1:] | target_states[:-1]
        paired_states = paired_states[:-1, :-1] | paired_states[1:, :-1] | paired_states[1:, 1:]
    return table


def fixed_and_curtail(success, pairs):
    stop = np.full(len(success), CAP)
    for t, (goals, retained) in possible().items():
        states = [goals[success[:, t - 1]]] + [retained[m[:, t - 1], k[:, t - 1]] for m, k in pairs]
        accept = np.all([s == 1 for s in states], axis=0)
        reject = np.any([s == 2 for s in states], axis=0)
        can_accept = np.all([(s & 1) != 0 for s in states], axis=0)
        can_reject = np.any([(s & 2) != 0 for s in states], axis=0)
        forced = accept | reject | (~can_accept & ~can_reject)
        if t == CAP:
            verdict = accept.astype(int) - reject.astype(int)
        if np.any(forced & (accept.astype(int) - reject.astype(int) != verdict)):
            raise ArithmeticError("early verdict changed")
        stop[forced] = t
    return (verdict, np.full(len(stop), CAP)), (verdict, stop)


def competing(positive, negative):
    answer = (positive < negative).astype(int) - (
        (negative <= positive) & (negative <= CAP)
    ).astype(int)
    return answer, np.minimum(CAP, np.minimum(positive, negative))


def discrete(success, pairs, schedule):
    pos = np.full((4, len(success)), NEVER)
    neg = np.full(len(success), NEVER)
    for t, spend in schedule.items():
        up, down, a, b, _ = routes(t, spend)
        j = t - 1
        pos[0] = np.minimum(pos[0], np.where(success[:, j] >= up, t, NEVER))
        neg = np.minimum(neg, np.where(success[:, j] <= down, t, NEVER))
        for i, (m, k) in enumerate(pairs, 1):
            pos[i] = np.minimum(pos[i], np.where(k[:, j] >= a[m[:, j]], t, NEVER))
            neg = np.minimum(neg, np.where(k[:, j] < b[m[:, j]], t, NEVER))
    return competing(pos.max(axis=0), neg)


def hit(x):
    return np.where(x.any(axis=1), 1 + x.argmax(axis=1), NEVER)


def betting(success, pairs):
    up, down, a, b = bounds(5)
    t = np.arange(1, CAP + 1)
    pos = hit(success >= up)
    neg = hit(t - success >= down)
    for m, k in pairs:
        pos = np.maximum(pos, hit(k >= a[t, m]))
        neg = np.minimum(neg, hit(m - k >= b[t, m]))
    return competing(pos, neg)


def evaluate(absolute, differences):
    def cumulative(x):
        return np.cumsum(x, axis=1, dtype=np.int16)

    successes = cumulative(absolute)
    pairs = [(cumulative(x != 0), cumulative(x > 0)) for x in differences]
    baseline, early = fixed_and_curtail(successes, pairs)
    if np.any(baseline[0] != discrete(successes, pairs, FIXED)[0]):
        raise ArithmeticError("terminal table mismatch")
    return dict(
        fixed=baseline,
        forced=early,
        group=discrete(successes, pairs, GROUP),
        betting=betting(successes, pairs),
    ), alarm([absolute] + [x != 0 for x in differences])
