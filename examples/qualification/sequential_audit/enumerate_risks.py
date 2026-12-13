"""Exact operating characteristics over every composition of the frozen binary frame."""

from __future__ import annotations

import argparse
import json
from itertools import product
from math import comb
from pathlib import Path

from contract import METHODS
from provider import boundaries
from verify import reference_table

from nisayon.engine.io import write_json

SUPPORT, REJECT, UNRESOLVED = "supported", "rejected", "unresolved"


def _verdict(lo, hi, lower, upper):
    return SUPPORT if upper <= lo else REJECT if lower >= hi else UNRESOLVED


def counts(size, cap, limit, method):
    """Enumerate all length-N binary paths by Pascal recursion on living prefixes.

    Count each possible suffix after a stop separately for every final K.
    The denominator for K failures is exactly C(N,K).
    """
    table = boundaries(size, limit, cap, method)
    if table != reference_table(size, limit, cap, method):
        raise ValueError("Stopping tables disagree")
    rows = [
        {
            "failures": k,
            "paths": comb(size, k),
            SUPPORT: 0,
            REJECT: 0,
            UNRESOLVED: 0,
            "reviewed_sum": 0,
            "different_from_fixed": 0,
        }
        for k in range(size + 1)
    ]
    fixed = reference_table(size, limit, cap, "fixed")[-1]
    live = {0: 1}
    for t in range(cap + 1):
        current = live
        live = {}
        for k in range(t + 1):
            paths = current.get(k, 0) + current.get(k - 1, 0)
            if not paths:
                continue
            decision = _verdict(*table[t - 1], k, k) if t else UNRESOLVED
            forced = method == "curtailed" and fixed[0] < k and k + cap - t < fixed[1]
            if t < cap and decision == UNRESOLVED and not forced:
                live[k] = paths
                continue
            for extra in range(cap - t + 1):
                terminal = k + extra
                different = decision != _verdict(*fixed, terminal, terminal)
                prefixes = paths * comb(cap - t, extra)
                for suffix in range(size - cap + 1):
                    weight = prefixes * comb(size - cap, suffix)
                    row = rows[terminal + suffix]
                    row[decision] += weight
                    row["reviewed_sum"] += weight * t
                    row["different_from_fixed"] += weight * different
    for row in rows:
        good = row["failures"] <= limit
        row["false_support"] = 0 if good else row[SUPPORT]
        row["false_reject"] = row[REJECT] if good else 0
        if sum(row[k] for k in (SUPPORT, REJECT, UNRESOLVED)) != row["paths"]:
            raise ArithmeticError("Lost probability mass")
        if 40 * max(row["false_support"], row["false_reject"]) >= row["paths"]:
            raise ArithmeticError("Directional risk bound failed")
        if method != "sequential" and row["different_from_fixed"]:
            raise ArithmeticError("A deterministic early exit changed the fixed decision")
    return rows


def _first(path, table, errors=0, *, curtail=False):
    failures = unknown = 0
    if curtail and table[-1][0] < 0 and table[-1][1] > len(table):
        return UNRESOLVED, 0
    for t, (x, (lo, hi)) in enumerate(zip(path, table, strict=False), 1):
        failures += x == 1
        unknown += x is None
        decision = _verdict(lo, hi, max(0, failures - errors), min(t, failures + unknown + errors))
        if decision != UNRESOLVED:
            return decision, t
        if curtail and failures > table[-1][0] and failures + len(table) - t < table[-1][1]:
            return UNRESOLVED, t
    return UNRESOLVED, len(table)


def small_paths():
    comparisons = 0
    witness = None
    for size in range(1, 11):
        for limit in range(size):
            for cap in range(1, size + 1):
                fixed = reference_table(size, limit, cap, "fixed")
                for method in METHODS:
                    table = reference_table(size, limit, cap, method)
                    expected = counts(size, cap, limit, method)
                    totals = [
                        dict.fromkeys(
                            (SUPPORT, REJECT, UNRESOLVED, "reviewed_sum", "different_from_fixed"), 0
                        )
                        for _ in expected
                    ]
                    for path in product((0, 1), repeat=size):
                        k = sum(path)
                        decision, stopped = _first(path, table, curtail=method == "curtailed")
                        row = totals[k]
                        row[decision] += 1
                        row["reviewed_sum"] += stopped
                        row["different_from_fixed"] += decision != _first(path, fixed)[0]
                        comparisons += 1
                        if witness is None and cap == size and decision == SUPPORT and k > limit:
                            witness = {
                                "N": size,
                                "limit": limit,
                                "truth_failures": k,
                                "path": list(path),
                                "first_support": stopped,
                                "method": method,
                                "conditional_paths": comb(size, k),
                            }
                    for row, wanted in zip(totals, expected, strict=True):
                        if any(row[key] != wanted[key] for key in row):
                            raise ArithmeticError("Direct path enumeration differs")
    if witness is None:
        raise ArithmeticError("Expected a finite mistaken-support witness")
    return comparisons, witness


def corrupted_paths():
    """For each true path allow an adversary to hide any bits and flip at most one."""
    size, limit = 8, 3
    table = reference_table(size, limit, size, "sequential")
    adverse = [0] * (size + 1)
    checks = 0
    for path in product((0, 1), repeat=size):
        k = sum(path)
        wrong = SUPPORT if k > limit else REJECT
        possible_error = False
        for masked in product((False, True), repeat=size):
            view = [None if hidden else x for hidden, x in zip(masked, path, strict=True)]
            for flip in range(-1, size):
                if flip >= 0 and masked[flip]:
                    continue
                corrupted = view.copy()
                if flip >= 0:
                    corrupted[flip] = 1 - corrupted[flip]
                decision, _ = _first(corrupted, table, errors=1)
                possible_error |= decision == wrong
                checks += 1
        adverse[k] += possible_error
    if any(40 * count >= comb(size, k) for k, count in enumerate(adverse)):
        raise ArithmeticError("Adversarial label risk exceeded")
    return {
        "N": size,
        "limit": limit,
        "error_bound": 1,
        "views": checks,
        "true_paths_with_any_possible_error_by_K": adverse,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    comparisons, witness = small_paths()
    result = {
        "schema": "nisayon.study.sequential-risk.v1",
        "size": 40,
        "maximum_failures": 8,
        "unit": "equally likely binary order conditional on total K",
        "interpretation": "Divide each count and reviewed_sum by paths. Binary truth, no missing labels or reference errors in the main table.",
        "small_path_comparisons": comparisons,
        "smallest_full_budget_false_support": witness,
        "adversarial_labels": corrupted_paths(),
        "by_cap": {str(cap): {m: counts(40, cap, 8, m) for m in METHODS} for cap in (24, 40)},
    }
    write_json(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k != "by_cap"}))


if __name__ == "__main__":
    main()
