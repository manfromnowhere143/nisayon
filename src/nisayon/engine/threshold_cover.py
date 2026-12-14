"""Small certificates of exclusion on the threshold lattice used by action_regions.

Each input region must already be justified by a violation of a necessary
condition. This module checks interval arithmetic, not that scientific premise.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass

from .action_regions import Region


@dataclass(frozen=True)
class Cover:
    chosen: tuple[str, ...]
    witnesses: tuple[float, ...]
    gaps: tuple[Region, ...]


def _check_inputs(regions):
    if not isinstance(regions, Mapping) or any(
        not isinstance(name, str) or not name or not isinstance(r, Region)
        for name, r in regions.items()
    ):
        raise ValueError("expected named threshold intervals")


def minimal_cover(regions: Mapping[str, Region]) -> Cover:
    """Cover the union, returning all gaps in [0,2] and a matching lower bound."""
    _check_inputs(regions)
    order = sorted(regions, key=lambda k: (regions[k].first, k))
    chosen, points, gaps = [], [], []
    i = 0
    target = 0.0
    while target is not None:
        best = None
        while i < len(order) and regions[order[i]].first <= target:
            name = order[i]
            i += 1
            if regions[name].last >= target and (
                best is None or regions[name].last > regions[best].last
            ):
                best = name
        if best is not None:
            chosen.append(best)
            points.append(target)
            target = regions[best].next_threshold
        elif i < len(order):
            next_start = regions[order[i]].first
            gaps.append(Region(target, math.nextafter(next_start, -math.inf)))
            target = next_start
        else:
            gaps.append(Region(target, 2.0))
            break
    return Cover(tuple(chosen), tuple(points), tuple(gaps))


def verify_cover(regions: Mapping[str, Region], proof: Cover) -> bool:
    """Verify a claimed minimum without optimizing. True means no setting remains.

    A valid partial proof returns False. Inconsistent evidence raises ValueError.
    Each witness lies in a chosen interval. If no available interval can contain
    two witnesses, no smaller subset can cover the same union.
    """
    _check_inputs(regions)
    if not isinstance(proof, Cover) or not all(
        isinstance(x, tuple) for x in (proof.chosen, proof.witnesses, proof.gaps)
    ):
        raise ValueError("invalid certificate")
    for name in proof.chosen:
        if not isinstance(name, str) or name not in regions:
            raise ValueError("unknown evidence")
    if len(set(proof.chosen)) != len(proof.chosen):
        raise ValueError("repeated evidence")
    previous = -1.0
    for name, t in zip(proof.chosen, proof.witnesses, strict=True):
        if not regions[name].contains(t) or t <= previous:
            raise ValueError("invalid lower-bound witness")
        previous = t
    for r in regions.values():
        if bisect_right(proof.witnesses, r.last) - bisect_left(proof.witnesses, r.first) > 1:
            raise ValueError("one interval covers multiple witnesses")

    # Independent sweep of all changes in membership, including one-float gaps.
    changes = defaultdict(lambda: [0, 0, 0])
    changes[0.0]
    for kind, items in enumerate(
        (regions.values(), (regions[k] for k in proof.chosen), proof.gaps)
    ):
        for r in items:
            if not isinstance(r, Region):
                raise ValueError("invalid gap")
            changes[r.first][kind] += 1
            if r.next_threshold is not None:
                changes[r.next_threshold][kind] -= 1
    total = selected = missing = 0
    for _, (a, b, c) in sorted(changes.items()):
        total += a
        selected += b
        missing += c
        if bool(total) != bool(selected) or missing != int(not total):
            raise ValueError("claimed coverage or gaps disagree with evidence")
    return not proof.gaps
