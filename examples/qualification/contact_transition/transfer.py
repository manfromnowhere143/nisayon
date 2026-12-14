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
    margins = []
    for index, (left, right, command) in enumerate(rules):
        if command not in actions:
            return {"status": "unresolved", "missing_command": command}
        a, b = actions[command]
        low, high = max(domain[0], left - error), min(domain[1], right + error)
        margins.append(min(low - a, b - high))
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
    # Descriptive on the new panel. No threshold or policy is refitted.
    remaining = 2 * min(margins)
    require(remaining == int(remaining), "expected half-micrometre inputs")
    return {"status": "supported", "remaining_half_um": int(remaining)}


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


def compare_margins(development, challenge):
    from nisayon.engine.contact_reference import dispatch_with_margin

    from .service_review import independent

    result = {}
    for key, design in development["designs"].items():
        result[key] = {}
        for name in ("fixture", "shared_bias_cancelled"):
            target = challenge["designs"][key]["actions_um"]
            case = design["cases"][name]
            error, domain = case["error_um"], case["domain_um"]
            actions = design["actions_um"]
            robust = dispatch_with_margin(actions, domain, error_um=error)
            margin = robust["margin_half_um"]
            if margin is None:
                result[key][name] = {
                    "original": {"status": "unavailable"},
                    "reserved": {"status": "unavailable"},
                    "dispatch": robust,
                }
                continue
            same(
                check_policy(actions, domain, robust["policy"], error)["remaining_half_um"],
                margin,
                "margin not attained",
            )
            for d in (margin, margin + 1):
                shrunk = {k: [2 * a + d, 2 * b - d] for k, (a, b) in actions.items() if b - a >= d}
                same(
                    independent(shrunk, [2 * v for v in domain], 2 * error),
                    d == margin,
                    "wrong margin",
                )
            result[key][name] = {
                "original": check_policy(target, domain, case["policy"], error),
                "reserved": check_policy(target, domain, robust["policy"], error),
                "dispatch": robust,
            }
    return result
