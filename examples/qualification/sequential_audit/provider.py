"""Optional finite-frame evidence producer. All decisions use integer arithmetic."""

from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory

from contract import MAX_BYTES, PLAN, RECORD, read, validate, validate_rule

from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json
from nisayon.qualification import assess_reference_sensitivity, freeze_monitoring_audit
from nisayon.qualification.context import tool_identity
from nisayon.qualification.models import fields


def implementation():
    here = Path(__file__).resolve().parent
    return digest(
        [file_digest(here / name) for name in ("provider.py", "contract.py")]
        + [digest(tool_identity())]
    )


LOADED_ID = implementation()


def _upper(size, null, cap, sequential):
    """First upper crossing, calibrated at exactly 'null' marked episodes.

    Each surviving count holds the number of complete length-size strings with
    that prefix count. All C(size, null) strings have equal probability. Keep
    the opposite tail alive even after it could have stopped a clean panel.
    """
    total = comb(size, null)
    alive = [total]
    spent = 0
    for t in range(1, cap + 1):
        following = [0] * (t + 1)
        for k, strings in enumerate(alive):
            marked = strings * (null - k) // (size - t + 1)
            following[k + 1] += marked
            following[k] += strings - marked
        alive = following
        upper = t + 1
        if sequential or t == cap:
            while upper and 40 * (spent + alive[upper - 1]) < total:
                upper -= 1
                spent += alive[upper]
                alive[upper] = 0
        yield upper


@lru_cache(maxsize=64)
def boundaries(size, limit, cap, method):
    """Inclusive low (support) and high (reject) counts at each scheduled look."""
    seq = method == "sequential"
    high = tuple(_upper(size, limit, cap, seq))
    successes = tuple(_upper(size, size - limit - 1, cap, seq))
    if method == "curtailed":
        # Even if every remaining label went against this outcome, the fixed
        # final test would still agree. No sequential error budget is spent.
        return tuple((t - successes[-1], high[-1]) for t in range(1, cap + 1))
    return tuple(
        (min(t - success, fail - 1), fail)
        for t, (success, fail) in enumerate(zip(successes, high, strict=True), 1)
    )


def freeze(spec):
    """Use the existing SDK sampler once. The outer identity binds the stopping rule."""
    fields(spec, {"frame", "bindings", "cap", "rule"})
    if not isinstance(spec["frame"], list):
        raise ValueError("Expected an episode frame")
    validate_rule(spec["rule"], len(spec["frame"]), spec["cap"])
    with TemporaryDirectory() as tmp:
        audit = freeze_monitoring_audit(
            spec["frame"],
            bindings=spec["bindings"],
            sample_sizes={"accepted": spec["cap"], "rejected": 0, "abstained": 0, "unanswered": 0},
            output=Path(tmp) / "draw.json",
        )
    plan = {
        "schema": PLAN,
        "audit": audit,
        "rule": dict(spec["rule"]),
        "implementation_sha256": implementation(),
    }
    validate(plan, [], digest(plan))
    return plan


def _fixed_sdk(plan, labels):
    """Evaluate the existing fixed-sample SDK only at its assigned endpoint."""
    rule, audit = plan["rule"], plan["audit"]
    rows = [
        {
            "audit_sha256": audit["sha256"],
            "episode_id": r["episode_id"],
            "outcome": r["outcome"],
            "reference_sha256": r["reference_sha256"],
        }
        for r in labels
    ]
    report = assess_reference_sensitivity(
        audit,
        rows,
        error_limits={
            key: {
                "max_errors": rule["max_errors"] if n else 0,
                "reference": rule["error_basis_sha256"] if n else "empty stratum",
                "reason": "",
            }
            for key, n in audit["sample_sizes"].items()
        },
        premise_failure_probability=0,
    )
    low, high = report["strata"]["accepted"]["failure_count_interval"]
    if high <= rule["maximum_failures"]:
        return "supported"
    if low > rule["maximum_failures"]:
        return "rejected"
    return "unresolved"


def _impossible(table, t, failures, unknown, budget):
    """Neither terminal decision is reachable, even with the most favorable suffix."""
    lo, hi = table[-1]
    cap = len(table)
    best = min(cap, failures + unknown + budget)
    worst = max(0, failures + cap - t - budget)
    return best > lo and worst < hi


def assess(plan, labels, *, expected_sha256):
    """Return the first decision or the next assigned ID. Reject any extra suffix."""
    size, cap = validate(plan, labels, expected_sha256)
    if plan["implementation_sha256"] != LOADED_ID:
        raise ValueError("The frozen implementation differs from the loaded provider")
    rule = plan["rule"]
    budget = rule["max_errors"]
    table = boundaries(size, rule["maximum_failures"], cap, rule["method"])
    reason = "next_label" if budget is not None else "unqualified_reference"
    verdict = "unresolved"
    failures = unknown = 0
    witness = None
    if budget is not None and rule["method"] == "curtailed" and _impossible(table, 0, 0, 0, budget):
        reason = "irreducible_uncertainty"
    for t, row in enumerate(labels, 1):
        if reason != "next_label":
            raise ValueError("Additional label after the stopping point")
        outcome = row["outcome"]
        if outcome == "invalid":
            reason = "invalid_reference"
            witness = None
            continue
        failures += outcome == "failure"
        unknown += outcome in ("unclear", "unmeasured")
        low, high = table[t - 1]
        minimum = max(0, failures - budget)
        maximum = min(t, failures + unknown + budget)
        witness = {
            "possible_prefix_failures": [minimum, maximum],
            "support_at_most": low,
            "reject_at_least": high,
        }
        if maximum <= low:
            verdict = "supported"
        elif minimum >= high:
            verdict = "rejected"
        if verdict != "unresolved":
            reason = "boundary_crossed"
        elif t == cap:
            reason = "budget_exhausted"
        elif rule["method"] == "curtailed" and _impossible(table, t, failures, unknown, budget):
            reason = "irreducible_uncertainty"
    if rule["method"] == "fixed" and len(labels) == cap and reason != "invalid_reference":
        if _fixed_sdk(plan, labels) != verdict:
            raise ValueError("Fixed boundary differs from SDK sensitivity analysis")
    next_id = (
        plan["audit"]["selected"][len(labels)]["episode_id"] if reason == "next_label" else None
    )
    return {
        "schema": RECORD,
        "plan_sha256": expected_sha256,
        "labels_sha256": digest(labels),
        "estimand": "failures_among_accepted_frame_episodes",
        "population": size,
        "cap": cap,
        "rule": dict(rule),
        "directional_risk_limit": {"numerator": 1, "denominator": 40},
        "inspected": len(labels),
        "failures": failures,
        "unknown": unknown,
        "witness": witness,
        "reason": reason,
        "next_episode_id": next_id,
        "verdict": verdict,
        "reference_truth_established": False,
        "deployment_decision": "unresolved",
        "automatic_acceptance": False,
    }


def _continue(previous, plan, pin, labels):
    fields(previous, {"plan", "labels", "assessment"})
    if digest(previous["plan"]) != pin:
        raise ValueError("Prior plan differs")
    before = previous["labels"]
    checked = assess(plan, before, expected_sha256=pin)
    if canonical_bytes(previous["assessment"]) != canonical_bytes(checked):
        raise ValueError("Prior assessment does not match the prefix")
    if checked["next_episode_id"] is None:
        raise ValueError("Prior record is terminal")
    if (
        not isinstance(labels, list)
        or len(labels) <= len(before)
        or labels[: len(before)] != before
    ):
        raise ValueError("Continuation must extend the unchanged prefix")


def _write(path, value):
    if len(json.dumps(value, indent=2, allow_nan=False)) + 1 > MAX_BYTES:
        raise ValueError("Record would exceed the portable size limit")
    write_json(path, value)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("freeze", allow_abbrev=False)
    new.add_argument("spec", type=Path)
    step = sub.add_parser("assess", allow_abbrev=False)
    step.add_argument("plan", type=Path)
    step.add_argument("--plan-sha256", required=True)
    step.add_argument("--labels", required=True, type=Path)
    step.add_argument("--previous", type=Path)
    step.add_argument("--previous-sha256")
    for command in (new, step):
        command.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.out.exists() or args.out.is_symlink():
            raise FileExistsError(args.out)
        if args.command == "freeze":
            plan = freeze(read(args.spec))
            _write(args.out, plan)
            print(json.dumps({"plan_sha256": digest(plan), "path": str(args.out)}))
            return 0
        plan, labels = read(args.plan), read(args.labels)
        fields(plan, {"schema", "audit", "rule", "implementation_sha256"})
        if plan["implementation_sha256"] != implementation():
            raise ValueError("The frozen implementation has changed")
        if (args.previous is None) != (args.previous_sha256 is None):
            raise ValueError("Continuation requires both the previous record and its SHA-256")
        if args.previous is not None:
            _continue(read(args.previous, pin=args.previous_sha256), plan, args.plan_sha256, labels)
        result = assess(plan, labels, expected_sha256=args.plan_sha256)
        _write(args.out, {"plan": plan, "labels": labels, "assessment": result})
        print(json.dumps({**result, "record_file_sha256": file_digest(args.out)}, allow_nan=False))
        return {"supported": 0, "rejected": 1, "unresolved": 3}[result["verdict"]]
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
