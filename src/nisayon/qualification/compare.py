"""Explicit exact/numerical comparisons; return the first differing JSON path."""

from __future__ import annotations

import math
from fractions import Fraction

from nisayon.engine.io import canonical_bytes


def difference(reference: object, candidate: object, contract: dict, path: str = "") -> dict | None:
    """Compare observations, not physical adequacy or the truth of an oracle."""
    if (
        contract["kind"] == "numerical"
        and (type(reference) is int or type(reference) is float)
        and (type(candidate) is int or type(candidate) is float)
    ):
        try:
            atol, rtol = contract.get("atol", 0), contract.get("rtol", 0)
            limit = atol + rtol * abs(reference)
            # Keep the existing conservative overflow boundary. Within it,
            # evaluate the relation on represented values: float subtraction
            # can round an exact JSON integer before computing the difference.
            equal = math.isfinite(limit) and abs(Fraction(candidate) - Fraction(reference)) <= (
                Fraction(atol) + Fraction(rtol) * abs(Fraction(reference))
            )
        except (OverflowError, ValueError):
            equal = False
    elif type(reference) is dict and type(candidate) is dict:
        if set(reference) != set(candidate):
            return {
                "path": path,
                "reason": "object_keys",
                "reference": sorted(reference),
                "candidate": sorted(candidate),
            }
        for key in sorted(reference):
            escaped = key.replace("~", "~0").replace("/", "~1")
            result = difference(reference[key], candidate[key], contract, path + "/" + escaped)
            if result is not None:
                return result
        return None
    elif type(reference) is list and type(candidate) is list:
        if len(reference) != len(candidate):
            return {
                "path": path,
                "reason": "length",
                "reference": len(reference),
                "candidate": len(candidate),
            }
        for index, (left, right) in enumerate(zip(reference, candidate, strict=True)):
            result = difference(left, right, contract, path + f"/{index}")
            if result is not None:
                return result
        return None
    else:
        equal = canonical_bytes(reference) == canonical_bytes(candidate)
    return (
        None
        if equal
        else {"path": path, "reason": "value", "reference": reference, "candidate": candidate}
    )
