"""Exposed arithmetic controls for the 13 December engine review.

This is a finite audit, not an acquisition policy, confidence-sequence library,
physical experiment or benchmark of competing selectors. It uses exact path
counts to distinguish a fixed-sample test from repeated inspection of that test.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from fractions import Fraction
from math import comb
from pathlib import Path

from nisayon.engine.predictive import assess_predictive_sufficiency


def ratio(value: Fraction) -> dict:
    return {
        "numerator": str(value.numerator),
        "denominator": str(value.denominator),
        "approximate": float(value),
    }


def rejected(n: int, s: int, method: str) -> bool:
    if method == "repeated_fixed_sample":
        # Two-sided equal-tail exact binomial test of the FAIR-COIN null.
        # A tail at alpha/2 = 1/40 is decisive, including equality.
        tail = sum(comb(n, k) for k in range(min(s, n - s) + 1))
        return 40 * tail <= 2**n
    if method == "jeffreys_mixture":
        # Integral of Bernoulli likelihood against Beta(1/2,1/2), divided
        # by the null likelihood 2**(-n). No log, quadrature or float roundoff.
        capital = Fraction(comb(2 * s, s) * comb(2 * (n - s), n - s), 2**n * comb(n, s))
        return capital >= 20  # Ville threshold 1/alpha, alpha = 1/20.
    raise ValueError(method)


def crossing_probability(horizon: int, method: str) -> Fraction:
    alive = {0: 1}
    crossed = 0
    for n in range(1, horizon + 1):
        successors: dict[int, int] = {}
        for s, paths in alive.items():
            for observed in (s, s + 1):
                successors[observed] = successors.get(observed, 0) + paths
        crossed *= 2
        alive = {}
        for s, paths in successors.items():
            if rejected(n, s, method):
                crossed += paths
            else:
                alive[s] = paths
        assert crossed + sum(alive.values()) == 2**n
    return Fraction(crossed, 2**horizon)


def brute_crossing(horizon: int, method: str) -> Fraction:
    # Independent traversal of all paths; no reuse of the absorbing recurrence.
    crossed = 0
    for path in range(2**horizon):
        successes = 0
        for n in range(1, horizon + 1):
            successes += (path >> (n - 1)) & 1
            if rejected(n, successes, method):
                crossed += 1
                break
    return Fraction(crossed, 2**horizon)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New JSON file; no overwrite")
    args = parser.parse_args()
    rows = []
    for horizon in (20, 40, 100):
        fixed = Fraction(
            sum(
                comb(horizon, s)
                for s in range(horizon + 1)
                if rejected(horizon, s, "repeated_fixed_sample")
            ),
            2**horizon,
        )
        repeated = crossing_probability(horizon, "repeated_fixed_sample")
        mixture = crossing_probability(horizon, "jeffreys_mixture")
        assert fixed <= Fraction(1, 20)
        assert mixture <= Fraction(1, 20)
        rows.append(
            {
                "horizon": horizon,
                "fixed_terminal_false_rejection": ratio(fixed),
                "inspect_fixed_test_every_prefix_false_rejection": ratio(repeated),
                "mixture_every_prefix_false_rejection": ratio(mixture),
            }
        )
    assert crossing_probability(100, "repeated_fixed_sample") > Fraction(1, 20)
    for method in ("repeated_fixed_sample", "jeffreys_mixture"):
        for horizon in range(1, 13):
            assert crossing_probability(horizon, method) == brute_crossing(horizon, method)

    # Target: equal-weight mixture of two session types. Only A in session_1
    # and B in session_2 are observed. Both worlds have zero-mean session
    # shifts over the target mixture and valid probabilities in every cell.
    observed_assignment = {"A": "session_1", "B": "session_2"}
    worlds = {
        "one": {
            "rate": {"A": Fraction(4, 5), "B": Fraction(3, 5)},
            "session_shift": {"session_1": Fraction(0), "session_2": Fraction(0)},
        },
        "two": {
            "rate": {"A": Fraction(3, 5), "B": Fraction(4, 5)},
            "session_shift": {"session_1": Fraction(1, 5), "session_2": Fraction(-1, 5)},
        },
    }
    for world in worlds.values():
        assert sum(world["session_shift"].values()) == 0
        for rate in world["rate"].values():
            assert all(0 <= rate + shift <= 1 for shift in world["session_shift"].values())
    observed = {
        name: {a: w["rate"][a] + w["session_shift"][observed_assignment[a]] for a in ("A", "B")}
        for name, w in worlds.items()
    }
    assert observed["one"] == observed["two"]
    best = {name: max(w["rate"], key=w["rate"].get) for name, w in worlds.items()}
    assert best["one"] != best["two"]

    losses = {"declared_world": {"A": 8, "B": 9}}
    admissibility = {"declared_world": {"A": "admissible", "B": "admissible"}}
    relative = assess_predictive_sufficiency(
        losses, admissibility=admissibility, regret_tolerance=0, absolute_loss_ceiling=9
    )
    absolute = assess_predictive_sufficiency(
        losses, admissibility=admissibility, regret_tolerance=0, absolute_loss_ceiling=5
    )
    assert relative["candidate_actions"] == ["A"]
    assert absolute["candidate_actions"] == []
    assert absolute["coverage"] == "not_established"
    result = {
        "schema": "nisayon.research.frontier-boundaries.v1",
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "study": "exposed_development_controls",
        "optional_stopping_premises": "independent fair Bernoulli trials; fixed null and score; no drift",
        "nominal_alpha": ratio(Fraction(1, 20)),
        "optional_stopping": rows,
        "independent_path_enumeration": {
            "methods": 2,
            "horizons": list(range(1, 13)),
            "status": "agreed",
        },
        "session_aliasing": {
            "target_population": "Equal-weight mixture of session_1 and session_2",
            "observation_model": "Independent Bernoulli draws in each observed policy/session cell",
            "observed_assignment": observed_assignment,
            "worlds": {
                k: {field: {a: ratio(v) for a, v in values.items()} for field, values in w.items()}
                for k, w in worlds.items()
            },
            "same_observed_laws": True,
            "best_target_population_policy": best,
            "conclusion": "More samples in these single-policy sessions cannot distinguish the worlds",
        },
        "absolute_requirement": {"loose_ceiling": relative, "strict_ceiling": absolute},
        "limits": [
            "Finite enumeration is not a proof of coverage at unbounded horizons.",
            "The mixture guarantee uses a nonnegative martingale and Ville's inequality under stated premises.",
            "No power, cost, optimal-allocation or physical-reliability advantage is measured.",
            "This does not test or change Nisayon's existing fixed confirmation protocol.",
            "No independent evaluator, owner case or reserved outcome was used.",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"output": str(args.out), "controls": "passed", "horizons": [20, 40, 100]}))


if __name__ == "__main__":
    main()
