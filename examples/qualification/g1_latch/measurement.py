"""Exact logger comparison. No task labels or simulator needed."""

import json
from collections import defaultdict
from itertools import combinations, groupby, product

from .plan import N


def minimum(differences, positions, distance):
    """Search every smaller set before returning all minimal fixed schedules."""
    for count in range(len(positions) + 1):
        choices = [
            schedule
            for schedule in combinations(positions, count)
            if all(len(diff.intersection(schedule)) >= distance for diff in differences)
        ]
        if choices:
            return {"count": count, "choices": choices}
    return None


def comparison(*, ends_powered):
    """Treat each measured loss bit as one channel. Supplied sums are exact."""
    positions = range(1, N - 1) if ends_powered else range(N)
    groups = defaultdict(list)
    with_runs, with_longest = set(), set()
    for bits in product((0, 1), repeat=len(positions)):
        lost = frozenset(k for k, off in zip(positions, bits, strict=True) if off)
        key = len(lost), sum(lost), sum(k**2 for k in lost)
        lengths = [len(list(g)) for bit, g in groupby(bits) if bit]
        groups[key].append(lost)
        with_runs.add((key, len(lengths)))
        with_longest.add((key, max(lengths, default=0)))

    differences = [a ^ b for group in groups.values() for a, b in combinations(group, 2)]
    return {
        "histories": sum(map(len, groups.values())),
        "moment_classes": len(groups),
        "alias_pairs": len(differences),
        "classes_with_outage_count": len(with_runs),
        "classes_with_longest_outage": len(with_longest),
        "exact": minimum(differences, positions, 1),
        "one_erasure": minimum(differences, positions, 2),
        "one_inversion": minimum(differences, positions, 3),
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "ends_powered": comparison(ends_powered=True),
                "unrestricted": comparison(ends_powered=False),
            },
            indent=2,
        )
    )
