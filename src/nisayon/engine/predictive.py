"""Exact finite-scenario predictive sufficiency, subordinate to qualification.

These are conditional identification bounds, not calibrated confidence bounds.
The caller supplies jointly possible losses and action admissibility for one
decision context. This module does not validate those models, execute an action,
estimate dynamics, select an experiment or replace fresh task confirmation.
"""

import math
from collections.abc import Mapping
from fractions import Fraction

MAX_SCENARIOS = 64
MAX_ACTIONS = 16
ADMISSIBILITY = {"admissible", "inadmissible", "unknown"}


def _number(value):
    if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
        raise ValueError("finite JSON numbers required; booleans are not measurements")
    return Fraction(value)


def _names(value, limit, kind):
    if not isinstance(value, Mapping) or not 1 <= len(value) <= limit:
        raise ValueError(f"between 1 and {limit} {kind} required")
    if any(type(name) is not str or not name.strip() for name in value):
        raise ValueError(f"nonblank {kind} identifiers required")
    return sorted(value)


def _ratio(value):
    # Never round an exact bound down to a displayed floating-point threshold.
    return {"numerator": str(value.numerator), "denominator": str(value.denominator)}


def assess_predictive_sufficiency(
    losses, *, admissibility, regret_tolerance, absolute_loss_ceiling
):
    """Bound a shared action's regret across a finite joint scenario set.

    losses[scenario][action] is a scalar loss, with identical action sets and
    units throughout. admissibility has the same shape and entries admissible,
    inadmissible or unknown. The caller must include constraints AND timing in
    this declaration. Unknown actions cannot be selected, but remain possible
    hindsight comparators so that missing feasibility cannot lower the bound.

    A shared action must be declared admissible in every scenario and meet both
    limits. Every tied minimum-regret action is returned; names never break a
    scientific tie. A finite set is not evidence that the true world lies in it.
    """
    scenarios = _names(losses, MAX_SCENARIOS, "scenarios")
    actions = _names(losses[scenarios[0]], MAX_ACTIONS, "actions")
    if not isinstance(admissibility, Mapping) or set(admissibility) != set(scenarios):
        raise ValueError("admissibility must cover exactly the supplied scenarios")
    tolerance, ceiling = _number(regret_tolerance), _number(absolute_loss_ceiling)
    if tolerance < 0:
        raise ValueError("regret tolerance must be nonnegative")
    values = {}
    for scenario in scenarios:
        row, allowed = losses[scenario], admissibility[scenario]
        if not isinstance(row, Mapping) or set(row) != set(actions):
            raise ValueError("loss rows must cover identical action sets")
        if not isinstance(allowed, Mapping) or set(allowed) != set(actions):
            raise ValueError("admissibility rows must cover identical action sets")
        if any(type(v) is not str or v not in ADMISSIBILITY for v in allowed.values()):
            raise ValueError("explicit admissible, inadmissible or unknown status required")
        values[scenario] = {a: _number(row[a]) for a in actions}
    shared = [a for a in actions if all(admissibility[s][a] == "admissible" for s in scenarios)]
    bounds = {}
    accepted = []
    for action in shared:
        # Each contrast uses the SAME scenario. Independent coordinate boxes
        # would erase shared uncertainty and can manufacture impossible pairs.
        contrasts = [
            (values[s][action] - values[s][other], s, other)
            for s in scenarios
            for other in actions
            if admissibility[s][other] != "inadmissible"
        ]
        regret = max(value for value, _, _ in contrasts)
        absolute = max(values[s][action] for s in scenarios)
        within = regret <= tolerance and absolute <= ceiling
        bounds[action] = {
            "worst_regret": _ratio(regret),
            "worst_absolute_loss": _ratio(absolute),
            "regret_witnesses": [
                {"scenario": s, "comparator": other}
                for value, s, other in contrasts
                if value == regret
            ],
            "absolute_loss_witnesses": [s for s in scenarios if values[s][action] == absolute],
            "meets_declared_limits": within,
        }
        if within:
            accepted.append((regret, action))
    minimum = min((r for r, _ in accepted), default=None)
    selected = [a for r, a in accepted if r == minimum]
    return {
        "schema": "nisayon.predictive.sufficiency.v1",
        "status": (
            "bounded_within_supplied_scenarios"
            if selected
            else "unresolved_within_supplied_scenarios"
            if shared
            else "no_shared_declared_admissible_action"
        ),
        "candidate_actions": selected,
        "shared_declared_admissible_actions": shared,
        "bounds": bounds,
        "regret_tolerance": _ratio(tolerance),
        "absolute_loss_ceiling": _ratio(ceiling),
        "coverage": "not_established",
        "task_confirmation": "not_assessed",
        "physical_authorization": "not_assessed",
        "scope": "exact finite supplied losses and admissibility; no probability or physical guarantee",
    }
