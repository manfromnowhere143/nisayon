"""Challenge development policies on a different panel without tuning."""

from fractions import Fraction

from nisayon.engine.contact_reference import choose
from nisayon.engine.contact_rules import require, same


def check_policy(actions, domain, policy, error):
    """Check the full preimage of each command. Give a concrete counterexample."""
    if not policy["covered"]:
        return {"status": "unavailable"}
    if error is None:
        error = Fraction(domain[1] - domain[0])
        rules = [(Fraction(domain[0]), Fraction(domain[1]), policy["constant"])]
    else:
        left = Fraction(policy["from_half_um"], 2)
        same(left == domain[0] - error, True, "wrong observation origin")
        rules = []
        for branch in policy["policy"]:
            right = Fraction(branch["through_half_um"], 2)
            require(left <= right, "inverted dispatch")
            rules.append((left, right, branch["command"]))
            left = right
        require(left == domain[1] + error, "uncovered observations")
    for index, (left, right, command) in enumerate(rules):
        if command not in actions:
            return {"status": "unresolved", "missing_command": command}
        a, b = actions[command]
        low, high = max(domain[0], left - error), min(domain[1], right + error)
        if low < a or high > b:
            # The preceding branch owns a shared edge. Stay strictly inside
            # the failing branch if a lower-edge incompatibility is found.
            y = right if high > b else left if index == 0 else (left + min(right, a + error)) / 2
            target = min(domain[1], y + error) if high > b else max(domain[0], y - error)
            require(not a <= target <= b and abs(y - target) <= error, "bad target witness")
            same(choose(policy, y), command, "incorrect dispatch witness")
            return {
                "status": "outside_envelope",
                "command": command,
                "reading_um": None if "constant" in policy else str(y),
                "true_target_um": str(target),
                "served_um": [a, b],
            }
    return {"status": "supported"}


def transfer(development, fresh):
    verdicts = {}
    for key, study in development["designs"].items():
        targets = fresh["designs"][key]["actions_um"]
        candidates = {}
        for name in ("fixture", "shared_bias_cancelled", "narrow_without_reading"):
            case = study["cases"][name]
            candidates[name] = check_policy(
                targets, case["domain_um"], case["policy"], case["error_um"]
            )
        bound = study["boundary"]
        if bound["status"] == "finite":
            candidates["development_limit"] = check_policy(
                targets,
                study["cases"]["fixture"]["domain_um"],
                bound["limit"],
                Fraction(bound["radius_half_um"], 2),
            )
        verdicts[key] = candidates
    return verdicts
