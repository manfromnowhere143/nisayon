"""Choose once from a finite menu, given an uncertain copy of one scalar.

Inputs are complete, paired outcomes on a finite list. Each row is charged
its worst attainable loss once. These operations provide no guarantee on
a new case, or when changing the copy changes the underlying system.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Case:
    """One baseline cost and a measured cost and eligibility for every action."""

    x: Fraction
    baseline: int
    costs: tuple[int, ...]
    eligible: tuple[bool, ...]

    def __post_init__(self):
        if (
            type(self.x) is not Fraction
            or type(self.baseline) is not int
            or self.baseline < 0
            or type(self.costs) is not tuple
            or not self.costs
            or type(self.eligible) is not tuple
            or len(self.costs) != len(self.eligible)
            or any(
                type(c) is not int or c < 0 or type(ok) is not bool or (ok and c > self.baseline)
                for c, ok in zip(self.costs, self.eligible, strict=True)
            )
        ):
            raise ValueError("expected a rational coordinate and complete paired costs and labels")


@dataclass(frozen=True)
class Rule:
    """The switch direction specifies which side owns the exact boundary."""

    cuts: tuple[Fraction, ...]
    actions: tuple[int, ...]
    right_on_tie: tuple[bool, ...]

    def __post_init__(self):
        if (
            not all(type(v) is tuple for v in (self.cuts, self.actions, self.right_on_tie))
            or len(self.cuts) != len(self.actions) - 1
            or len(self.cuts) != len(self.right_on_tie)
            or any(type(x) is not Fraction for x in self.cuts)
            or any(b <= a for a, b in zip(self.cuts, self.cuts[1:], strict=False))
            or any(type(i) is not int or i < 0 for i in self.actions)
            or any(type(b) is not bool for b in self.right_on_tie)
        ):
            raise ValueError("invalid ordered decision rule")

    def _cell(self, x: Fraction) -> int:
        if type(x) is not Fraction:
            raise ValueError("readings must be exact fractions")
        for i, (cut, right) in enumerate(zip(self.cuts, self.right_on_tie, strict=True)):
            if x < cut or (x == cut and not right):
                return i
        return len(self.cuts)

    def choose(self, x: Fraction) -> int:
        return self.actions[self._cell(x)]

    def possible(self, x: Fraction, error: Fraction) -> tuple[int, ...]:
        _radius(error)
        if type(x) is not Fraction:
            raise ValueError("readings must be exact fractions")
        return tuple(sorted(set(self.actions[self._cell(x - error) : self._cell(x + error) + 1])))


@dataclass(frozen=True)
class Result:
    """Indices refer to input order. A failed case earns no credit for saving."""

    violations: tuple[int, ...]
    saving: int

    @property
    def qualifies(self) -> bool:
        return not self.violations and self.saving > 0


def _radius(error):
    if type(error) is not Fraction or error < 0:
        raise ValueError("expected a nonnegative exact error radius")


def _table(rows):
    if not rows or any(not isinstance(r, Case) for r in rows):
        raise ValueError("expected a nonempty table of cases")
    width = len(rows[0].costs)
    if any(len(r.costs) != width for r in rows):
        raise ValueError("missing menu entries")
    penalty = 1 + sum(r.baseline for r in rows)
    return [
        tuple(c if ok else penalty + r.baseline for c, ok in zip(r.costs, r.eligible, strict=True))
        for r in rows
    ]


def evaluate(rows: list[Case], rule: Rule, error: Fraction) -> Result:
    """Check a fixed rule on every possible reading in each closed interval."""
    _radius(error)
    costs = _table(rows)
    if max(rule.actions) >= len(costs[0]):
        raise ValueError("unknown menu index")
    bad = []
    saving = 0
    for i, r in enumerate(rows):
        worst = max(costs[i][a] for a in rule.possible(r.x, error))
        if worst > r.baseline:
            bad.append(i)
        else:
            saving += r.baseline - worst
    return Result(tuple(bad), saving)


def _windows(xs, error):
    # Sorted intervals of equal radius. An unextended right endpoint
    # means the current window is contained in a previous one.
    right = 0
    for left, x in enumerate(xs):
        previous = right
        while right < len(xs) and xs[right] - x <= 2 * error:
            right += 1
        if right > previous:
            yield left, right


def optimize(rows: list[Case], error: Fraction) -> tuple[Rule, Result]:
    """Minimize violations, then maximize guaranteed savings on conforming cases.

    For each maximal simultaneous set one action suffices. When a row
    leaves the sweep its worst loss is final. Of prefixes with the same
    active losses, keep only the cheapest, then lexicographically first.
    State count can grow quickly with overlap and menu width.
    """
    _radius(error)
    ordered = sorted(rows, key=lambda r: r.x)
    costs = _table(ordered)
    xs = [r.x for r in ordered]
    windows = list(_windows(xs, error))
    states = {(): (0, ())}
    cuts = []
    for j, (left, right) in enumerate(windows):
        if j + 1 < len(windows):
            end = windows[j + 1][0]
            # The extreme left-only and right-only intervals are disjoint.
            cuts.append((xs[end - 1] + xs[right]) / 2)
        else:
            end = right
        following = {}
        for live, (charged, sequence) in states.items():
            for arm in range(len(costs[0])):
                worst = tuple(
                    max(costs[i][arm], live[i - left] if i - left < len(live) else 0)
                    for i in range(left, right)
                )
                key = worst[end - left :]
                candidate = (charged + sum(worst[: end - left]), sequence + (arm,))
                if key not in following or candidate < following[key]:
                    following[key] = candidate
        states = following
    total, actions = states[()]
    rule = Rule(tuple(cuts), actions, (True,) * len(cuts))
    result = evaluate(rows, rule, error)
    baseline = sum(r.baseline for r in rows)
    if total != baseline - result.saving + len(result.violations) * (baseline + 1):
        raise ArithmeticError("decision rule does not attain the computed loss")
    return rule, result


def frontier(rows: list[Case]) -> list[tuple[Fraction, int, int]]:
    """First radius of each new (violation count, saving) pair, including zero.

    The optimal loss is nondecreasing as intervals widen. Equal endpoint
    scores therefore certify all intervening radii without further solves.
    """
    _table(rows)
    radii = sorted({abs(a.x - b.x) / 2 for i, a in enumerate(rows) for b in rows[: i + 1]})
    seen = {}

    def score(i):
        if i not in seen:
            _, r = optimize(rows, radii[i])
            seen[i] = (len(r.violations), r.saving)
        return seen[i]

    def changes(i, j):
        if score(i) == score(j):
            return
        if j == i + 1:
            yield (radii[j], *score(j))
            return
        mid = (i + j) // 2
        yield from changes(i, mid)
        yield from changes(mid, j)

    return [(radii[0], *score(0)), *changes(0, len(radii) - 1)]
