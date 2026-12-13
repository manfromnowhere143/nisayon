"""Recompute an externally pinned audit without importing the producer or its handlers."""

from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from math import comb
from pathlib import Path

from contract import RECORD, read, validate

from nisayon.engine.io import canonical_bytes, digest
from nisayon.qualification.models import fields


def _choose(n, k):
    return comb(n, k) if 0 <= k <= n else 0


def _tail(size, total, cap, lower):
    """Count binary *prefixes*, using binomial suffix counts at each look.

    No transition probabilities or propagation of full-population masses.
    Lower and upper tails have different null populations.
    """
    remaining = (comb(size, total) - 1) // 40
    prefixes = {0: 1}
    cuts = []
    for t in range(1, cap + 1):
        prefixes = {k: prefixes.get(k, 0) + prefixes.get(k - 1, 0) for k in range(t + 1)}
        cut = -1 if lower else t + 1
        for k in range(t + 1) if lower else range(t, -1, -1):
            weight = prefixes[k] * _choose(size - t, total - k)
            if weight > remaining:
                break
            remaining -= weight
            cut = k
            del prefixes[k]
        cuts.append(cut)
    return cuts


@lru_cache(maxsize=64)
def reference_table(size, limit, cap, method):
    if method == "sequential":
        left = _tail(size, limit + 1, cap, True)
        right = _tail(size, limit, cap, False)
        return tuple((min(lo, hi - 1), hi) for lo, hi in zip(left, right, strict=True))

    # Direct hypergeometric tails at the terminal look, with no earlier looks.
    def mass(total, k):
        return _choose(total, k) * _choose(size - total, cap - k)

    threshold = (comb(size, cap) - 1) // 40
    lo, hi = -1, cap + 1
    tail = 0
    for k in range(cap + 1):
        tail += mass(limit + 1, k)
        if tail <= threshold:
            lo = k
    tail = 0
    for k in range(cap, -1, -1):
        tail += mass(limit, k)
        if tail <= threshold:
            hi = k
    if method == "fixed":
        return tuple([(-1, t + 1) for t in range(1, cap)] + [(lo, hi)])
    if method != "curtailed":
        raise ValueError("Unknown method")
    return tuple((lo - (cap - t), hi) for t in range(1, cap + 1))


def recompute(plan, labels, pin):
    """Use disjoint successes/failures and worst-case completions at each look."""
    size, cap = validate(plan, labels, pin)
    rule = plan["rule"]
    table = reference_table(size, rule["maximum_failures"], cap, rule["method"])
    errors = rule["max_errors"]
    verdict = "unresolved"
    reason = "unqualified_reference" if errors is None else "next_label"
    witness = None
    counts = {"success": 0, "failure": 0, "unclear": 0, "unmeasured": 0, "invalid": 0}

    def can_resolve(t):
        # Try both extreme fills of the unfinished panel.
        required_clean = cap - table[-1][0]
        available_clean = max(0, counts["success"] + cap - t - errors)
        available_adverse = max(0, counts["failure"] + cap - t - errors)
        return available_clean >= required_clean or available_adverse >= table[-1][1]

    if rule["method"] == "curtailed" and errors is not None and not can_resolve(0):
        reason = "irreducible_uncertainty"
    for t, label in enumerate(labels, 1):
        if reason != "next_label":
            raise ValueError("Record continues beyond the first stop")
        counts[label["outcome"]] += 1
        if counts["invalid"]:
            reason, witness = "invalid_reference", None
            continue
        lo, hi = table[t - 1]
        certain_successes = max(0, counts["success"] - errors)
        certain_failures = max(0, counts["failure"] - errors)
        witness = {
            "possible_prefix_failures": [certain_failures, t - certain_successes],
            "support_at_most": lo,
            "reject_at_least": hi,
        }
        if certain_successes >= t - lo:
            verdict, reason = "supported", "boundary_crossed"
        elif certain_failures >= hi:
            verdict, reason = "rejected", "boundary_crossed"
        elif t == cap:
            reason = "budget_exhausted"
        elif rule["method"] == "curtailed" and not can_resolve(t):
            reason = "irreducible_uncertainty"
    return {
        "schema": RECORD,
        "plan_sha256": pin,
        "labels_sha256": digest(labels),
        "estimand": "failures_among_accepted_frame_episodes",
        "population": size,
        "cap": cap,
        "rule": rule,
        "directional_risk_limit": {"numerator": 1, "denominator": 40},
        "inspected": len(labels),
        "failures": counts["failure"],
        "unknown": counts["unclear"] + counts["unmeasured"],
        "witness": witness,
        "reason": reason,
        "next_episode_id": plan["audit"]["selected"][len(labels)]["episode_id"]
        if reason == "next_label"
        else None,
        "verdict": verdict,
        "reference_truth_established": False,
        "deployment_decision": "unresolved",
        "automatic_acceptance": False,
    }


def verify(record, expected_plan):
    fields(record, {"plan", "labels", "assessment"})
    result = recompute(record["plan"], record["labels"], expected_plan)
    if canonical_bytes(result) != canonical_bytes(record["assessment"]):
        raise ValueError("Recorded assessment differs from the reference calculation")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("record", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--plan-sha256", required=True)
    args = parser.parse_args()
    try:
        result = verify(read(args.record, pin=args.sha256), args.plan_sha256)
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps({"review": "matched", "assessment": result}, allow_nan=False))
    return {"supported": 0, "rejected": 1, "unresolved": 3}[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
