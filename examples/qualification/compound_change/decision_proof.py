"""Exercise existing finite identification without equating a model label to release.

The reference survivor calculation uses coordinate set intersection, separately
from the engine's maximum-residual implementation. These are authored controls,
not independent scientific replication or an experiment-selection advantage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from itertools import permutations
from pathlib import Path

from nisayon.engine.identifiability import assess_decision

HERE = Path(__file__).resolve().parent


def reference_survivors(observed, predictions, error):
    eligible = set(predictions)
    for i, value in enumerate(observed):
        eligible &= {
            name for name, row in predictions.items() if value - error <= row[i] <= value + error
        }
    return sorted(eligible)


def relation(reading, error, limit):
    if reading is None:
        return "unresolved"
    return (
        "supported"
        if reading + error <= limit
        else "rejected"
        if reading - error > limit
        else "unresolved"
    )


def prove(protocol):
    limit = protocol["threshold"]
    rows = []
    order_checks = 0
    for case in protocol["cases"]:
        names = set(case["predictions"])
        if set(case["travel"]) != names:
            raise ValueError("travel must cover every joint state")
        labels = {
            name: "supported" if value <= limit else "rejected"
            for name, value in case["travel"].items()
        }
        observed, predictions, error = case["observed"], case["predictions"], case["error_bound"]
        assessment = assess_decision(
            observed, predictions, decision_labels=labels, error_bound=error
        )
        survivors = reference_survivors(observed, predictions, error)
        if assessment["survivors"] != survivors:
            raise ValueError("engine/reference survivor disagreement")
        previous = names
        for n in range(1, len(observed) + 1):
            current = set(
                reference_survivors(observed[:n], {k: v[:n] for k, v in predictions.items()}, error)
            )
            if not current <= previous:
                raise ValueError("valid added constraints expanded the feasible set")
            previous = current
        for ordering in permutations(range(len(observed))):
            permuted = assess_decision(
                [observed[i] for i in ordering],
                {k: [v[i] for i in ordering] for k, v in predictions.items()},
                decision_labels=labels,
                error_bound=error,
            )
            if permuted["decision"] != assessment["decision"] or permuted["survivors"] != survivors:
                raise ValueError("constraint order changed the result")
            order_checks += 1
        confirmation = case["confirmation"]
        joint = (
            survivors
            if confirmation is None
            else [
                name
                for name in survivors
                if abs(case["travel"][name] - confirmation["reading"])
                <= confirmation["error_bound"]
            ]
        )
        measured = relation(case["combined_reading"], error, limit)
        confirmed = (
            "unresolved"
            if confirmation is None
            else relation(confirmation["reading"], confirmation["error_bound"], limit)
        )
        if not joint:
            decision, reason = "invalid", "model_evidence_inconsistent"
        elif confirmation is None:
            decision, reason = "unresolved", "confirmation_missing"
        elif "unresolved" in (measured, confirmed):
            decision, reason = "unresolved", "measurement_obligation_unresolved"
        elif len({labels[name] for name in joint}) != 1:
            decision, reason = "unresolved", "opposed_joint_states"
        else:
            decision, reason = labels[joint[0]], "finite_model_and_measurement_obligations_met"
        margins = [limit - case["travel"][name] for name in joint]
        rows.append(
            {
                "id": case["id"],
                "engine": assessment,
                "reference_survivors": survivors,
                "joint_survivors_after_confirmation": joint,
                "margin_bounds_um": [min(margins), max(margins)] if margins else None,
                "measurement_relation": measured,
                "confirmation_relation": confirmed,
                "scoped_decision": decision,
                "reason": reason,
            }
        )
    precision = []
    for error in (50, 99, 100, 150, 199, 200):
        outcomes = {
            str(truth): sorted(
                {
                    relation(center, error, limit)
                    for center in range(truth - error, truth + error + 1)
                }
            )
            for truth in (1200, 1600)
        }
        precision.append({"error_bound_um": error, "possible_interval_verdicts": outcomes})
    return {
        "schema": "nisayon.compound_change.decision_proof_result.v1",
        "cases": rows,
        "constraint_order_checks": order_checks,
        "precision": precision,
        "coverage": "not_established",
        "deployment_decision": "unresolved",
        "scope": "Exact finite supplied states and integer-micrometre controls; no physical observation, independent replication or population guarantee",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raw = (HERE / "decision-proof-protocol.json").read_bytes()
    result = prove(json.loads(raw))
    result["protocol_sha256"] = hashlib.sha256(raw).hexdigest()
    result["source_sha256"] = {
        "decision_proof.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "identifiability.py": hashlib.sha256(
            (HERE.parents[2] / "src/nisayon/engine/identifiability.py").read_bytes()
        ).hexdigest(),
    }
    with args.out.open("x") as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "cases": len(result["cases"]),
                "constraint_order_checks": result["constraint_order_checks"],
                "deployment_decision": "unresolved",
            }
        )
    )


if __name__ == "__main__":
    main()
