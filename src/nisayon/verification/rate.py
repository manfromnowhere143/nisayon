"""Exact finite arithmetic for the registered four-endpoint simulation experiment."""

from __future__ import annotations

import re
from fractions import Fraction

from nisayon.engine.io import digest

CAP = 300
LOOKS = (64, 128, 256, 300)
VERSION = "nisayon.fixed-weight.rate.v1"
MEASURES = ("final", "early", "higher", "hold")


def _pin(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value) is not None


def factors(loss: int):
    """Return integer numerators in {-1,0,+1} order. Shared denominator 400."""
    if type(loss) is not int or loss not in (5, 10):
        raise ValueError("Only the two registered loss margins are supported")
    delta = loss // 5
    return (
        [400 + 11 * (20 * x + delta) for x in (-1, 0, 1)],
        [400 - 9 * (20 * x + delta) for x in (-1, 0, 1)],
    )


def _bits(x):
    return isinstance(x, list) and len(x) == 4 and all(type(v) is int and v in (0, 1) for v in x)


def _diagnostic(columns):
    n = len(columns[0])
    for name, values in zip(MEASURES, columns, strict=True):
        if 40 * abs(sum(values[: n // 2]) - sum(values[n // 2 :])) >= 9 * n:
            return f"split_drift:{name}"
        switches = sum(x != y for x, y in zip(values, values[1:], strict=False))
        if 8 <= sum(values) <= n - 8 and 10 * switches <= n - 1:
            return f"serial_dependence:{name}"
    return None


def run(plan: dict, rows: list, *, replay=False):
    """One ordered session per block. Replay may stop reading at the first boundary.

    Live records instead must end there. Plan identity is supplied by the caller.
    Unmeasured independence and undisclosed prior looks cannot be attested here.
    """
    if not isinstance(plan, dict) or set(plan) != {"loss_pp", "configuration", "blocks"}:
        raise ValueError("invalid plan")
    loss = plan["loss_pp"]
    plus, minus = factors(loss)
    order = plan["blocks"]
    if (
        not _pin(plan["configuration"])
        or not isinstance(order, list)
        or not 1 <= len(order) <= CAP
        or not all(isinstance(k, str) and k.strip() for k in order)
        or len(set(order)) != len(order)
    ):
        raise ValueError("Expected a pinned configuration and unique ordered block IDs")
    if not isinstance(rows, list):
        raise ValueError("Expected ordered paired rows")
    columns = [[] for _ in MEASURES]
    first = [None] * 4
    wealth = [[1, 1] for _ in MEASURES]
    den = 1
    t = 0
    decision = "unresolved"
    flags = []
    negative = []
    for i, row in enumerate(rows, 1):
        if i > len(order) or t != i - 1 or decision != "unresolved":
            flags.append("unplanned_continuation")
            break
        if not isinstance(row, dict) or set(row) != {
            "block",
            "configuration",
            "candidate",
            "reference",
        }:
            flags.append("schema")
            break
        if row["block"] != order[i - 1]:
            flags.append("block_reused_or_out_of_order")
            break
        if row["configuration"] != plan["configuration"]:
            flags.append("configuration_drift")
            break
        c, r = row["candidate"], row["reference"]
        if not _bits(c) or not _bits(r):
            flags.append("invalid_outcome")
            break
        t = i
        den *= 400
        wealth[0][0] *= 97 if c[0] else 27
        wealth[0][1] *= 8 if c[0] else 18
        columns[0].append(c[0])
        for j in range(1, 4):
            d = c[j] - r[j]
            columns[j].append(abs(d))
            wealth[j][0] *= plus[d + 1]
            wealth[j][1] *= minus[d + 1]
        if t in LOOKS and (flag := _diagnostic(columns)):
            flags.append(flag)
            break
        for j, (pos, neg) in enumerate(wealth):
            if pos >= 20 * (den if j else 90**t) and first[j] is None:
                first[j] = t
            if neg >= 80 * (den if j else 9**t):
                negative.append(MEASURES[j])
        if negative:
            decision = "reject"
        elif all(first):
            decision = "accept"
        if decision != "unresolved" and replay:
            break
    if decision == "unresolved" and t != len(order) and not flags:
        flags.append("truncated_unresolved")
    if flags:
        decision = "unresolved"
    return dict(verdict=decision, blocks=t, first_support=first, negative=negative, flags=flags)


def certificate(plan: dict, rows: list, *, expected_plan_sha256: str, expected_rows_sha256: str):
    if digest(plan) != expected_plan_sha256 or digest(rows) != expected_rows_sha256:
        raise ValueError("supplied evidence differs from trusted pins")
    result = run(plan, rows)
    return dict(
        schema=VERSION,
        plan_sha256=expected_plan_sha256,
        rows_sha256=expected_rows_sha256,
        scope="conditional simulation study only",
        deployment="unresolved",
        arms=["sequential rate rule"],
        estimand="probability of final lift and three paired differences in success probability",
        minimum="9/10",
        loss=str(Fraction(plan["loss_pp"], 100)),
        cap=len(plan["blocks"]),
        alpha={"joint_accept": "1/20", "any_reject": "1/20", "reject_local": "1/80"},
        assumptions={
            "fixed_schedule": "flagged" if result["flags"] else "no observed violation",
            "stable_configuration": "unverified" if result["flags"] else "matched in supplied rows",
            "conditional_means": "unverified",
            "reset_independence": "unverified",
            "undisclosed_looks": "unverified",
            "diagnostic_looks": [n for n in LOOKS if n <= result["blocks"]],
        },
        power=None,
        power_scope="model-dependent, see the separate operating-characteristic table",
        **result,
    )


def verify(record, plan, rows, **pins):
    if digest(record) != digest(certificate(plan, rows, **pins)):
        raise ValueError("rate certificate did not reproduce")
    return True
