"""Exact dispatch trees for a bounded six-release service model."""

import json
from functools import cache
from itertools import combinations

from nisayon.engine.contact_rules import require

from ..ricci_timing.contract import WINDOW

PAIRS = tuple(combinations(WINDOW, 2))
# Keys are observation histories. A key in a policy means submit at the next
# release. In a history, "." means omit, "+" timely and "-" late.
Policy = frozenset[str]


def prepend(symbol, tree):
    return frozenset(symbol + path for path in tree)


@cache
def synthesize(cases, queued, t=225, misses=0, blocked=0) -> Policy | None:
    """Return a causal witness for every possible case, or None if impossible."""
    if not cases:
        return frozenset()
    if misses == 3:
        return None
    if t > 230 and not blocked:
        return frozenset()  # Ordinary service resumes with the first available fast job.
    omitted = synthesize(cases, queued, t + 1, misses + 1, max(0, blocked - 1))
    if omitted is not None:
        return prepend(".", omitted)
    if blocked:
        return None
    fast = tuple(p for p in cases if t in p)
    slow = tuple(p for p in cases if t not in p)
    yes = synthesize(fast, queued, t + 1, 0, 0)
    no = synthesize(slow, queued, t + 1, misses + 1, 1 if queued else 2)
    if yes is None or no is None:
        return None
    return frozenset({""}) | prepend("+", yes) | prepend("-", no)


def families(cases):
    for k in range(1, len(cases) + 1):
        yield from combinations(cases, k)


def solve(queued):
    viable = tuple(p for p in PAIRS if synthesize((p,), queued) is not None)
    trees = {
        group: tree for group in families(viable) if (tree := synthesize(group, queued)) is not None
    }
    # Incompatible pairs cannot receive the same message under any causal policy.
    packing = max(
        (g for g in families(viable) if all(pair not in trees for pair in combinations(g, 2))),
        key=len,
    )
    # Search for a matching upper bound. No assumption that packing and cover
    # coincide on other service models. A gap here would prevent a conclusion.
    covers = (
        groups
        for groups in combinations(trees, len(packing))
        if set().union(*groups) == set(viable)
    )
    cover = min(covers, key=lambda groups: sum(map(len, groups)), default=None)
    require(cover is not None, "no tight certificate")
    return {
        "queued": queued,
        "viable": viable,
        "packing": packing,
        "bits": (len(cover) - 1).bit_length(),
        "messages": [{"cases": group, "submit_after": sorted(trees[group])} for group in cover],
    }


if __name__ == "__main__":
    print(json.dumps([solve(q) for q in (False, True)]))
