"""Post-comparison sensitivity to the integer tolerance on the same camera records."""

import argparse
from fractions import Fraction
from itertools import combinations
from math import isqrt

from nisayon.engine.io import canonical_bytes, decode_json, digest, write_json
from nisayon.instrumentation.planar import audit_planar

from .conventional import intersection
from .study import RESULTS, SCALE, _cases


def _ceil_root(square):
    floor = isqrt(int(square))
    return floor + int(floor**2 < square)


def thresholds(packet, report):
    """First integer tolerances allowing pairs, a common shift, and guaranteed fit."""
    plan = packet["contract"]
    shared = plan["shared_radius"]
    if {r["local_radius"] for r in plan["planned_trials"]} != {1}:
        raise ValueError("uniform rounding radius required")
    points = [r["xy"] for r in packet["capture"]["attempts"] if r["status"] == "observed"]
    if not points:
        return None
    free = report["unrestricted"]
    center2 = sum(Fraction(a["numerator"], a["denominator"]) ** 2 for a in free["center"])
    if center2 > shared**2:
        raise ValueError("unrestricted optimum is outside the specified bound")
    power = free["minimum_power"]
    r2 = Fraction(power["numerator"], power["denominator"]) + (plan["tolerance"] + 1) ** 2
    diameter2 = max(
        ((a - c) ** 2 + (b - d) ** 2 for (a, b), (c, d) in combinations(points, 2)), default=0
    )
    outer = _ceil_root(max(x * x + y * y for x, y in points))
    pair = max(0, _ceil_root(Fraction(diameter2, 4)) - 1, outer - shared - 1)
    joint = max(0, _ceil_root(r2) - 1)
    sure = outer + shared + 1 if len(points) == len(plan["planned_trials"]) else None
    # Independent circle-intersection check at the first feasible integer
    # and its predecessor. Feasibility is monotone as the disks grow.
    for t in sorted({pair - 1, pair, joint - 1, joint}):
        if t < 0:
            continue
        geometry = [(x, y, t + 1) for x, y in points] + [(0, 0, shared)]
        if intersection(geometry) != (t >= pair, t >= joint):
            raise ValueError("tolerance boundary mismatch")
    return {
        "pair": pair,
        "joint": joint,
        "all_realizations": sure,
        "gap": joint - pair,
        "active": [v["trial_id"] for v in free["support"]],
    }


def sensitivity():
    primary = decode_json((RESULTS / "results.json").read_bytes())["cases"]
    records = {}
    for key, packet in _cases():
        if packet["contract"]["tolerance"] != SCALE // 2:
            continue
        pins = primary[key]
        report = audit_planar(
            canonical_bytes(packet),
            contract_sha256=pins["contract_sha256"],
            capture_sha256=pins["capture_sha256"],
        )
        if digest(report) != pins["report_sha256"]:
            raise ValueError("changed source report")
        records[key] = thresholds(packet, report)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=str)
    args = parser.parse_args()
    rows = sensitivity()
    if args.out:
        from pathlib import Path

        write_json(Path(args.out), rows)
    elif canonical_bytes(rows) != canonical_bytes(
        decode_json((RESULTS / "sensitivity.json").read_bytes())
    ):
        raise ValueError("sensitivity changed")
    for kind in ("image", "fold"):
        group = {k: r for k, r in rows.items() if ("-fold-" in k) == (kind == "fold")}
        measured = {k: r["gap"] for k, r in group.items() if r}
        print(
            kind,
            len(group),
            "assigned,",
            len(measured),
            "with readings,",
            sum(g > 0 for g in measured.values()),
            "positive gaps",
        )
        key = max(measured, key=measured.get)
        print(key, group[key])


if __name__ == "__main__":
    main()
