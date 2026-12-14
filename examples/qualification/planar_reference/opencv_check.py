"""Post hoc numeric control on the original rounded image residuals.

Use the frozen CameraCalibration01 OpenCV 5 environment. This is a feasible
center comparison for the observed rows only. It is not a conformance test.
"""

import argparse
import hashlib
import json
from fractions import Fraction
from math import ceil, isqrt
from pathlib import Path

import cv2
import numpy as np


def _threshold(square):
    floor = isqrt(int(square))
    return max(0, floor + int(floor**2 < square) - 1)


def _measure(points, units):
    # units = number of millionths of a pixel per input unit.
    array = np.array(points, dtype=np.float64) / units
    center, radius = cv2.minEnclosingCircle(array.astype(np.float32))
    x, y = (Fraction(v) * units for v in center)
    if x * x + y * y > 500_000**2:
        raise ValueError("returned center lies outside the shared bound")
    # Recheck the returned center in the original integer coordinates.
    # A candidate with all rows in range proves possibility. A miss by
    # this candidate cannot by itself exclude every other center.
    maximum = max((x - a) ** 2 + (y - b) ** 2 for a, b in points)
    r = Fraction(radius) * units
    return {
        "returned_first": max(0, ceil(r) - 1),
        "rechecked_first": _threshold(maximum),
        "covers_original_coordinates": r * r >= maximum,
    }


def run(inputs, results):
    if (cv2.__version__, np.__version__) != ("5.0.0", "2.5.5"):
        raise ValueError("use the frozen OpenCV 5 comparison environment")
    reference = json.loads((results / "results.json").read_bytes())["cases"]
    rows = {}
    for name, record in reference.items():
        if not name.endswith("-500000"):
            continue
        raw = (inputs / f"{name}.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != record["capture_sha256"]:
            raise ValueError("regenerated camera input differs")
        packet = json.loads(raw)
        plan = packet["contract"]
        if plan["shared_radius"] != 500_000 or {
            p["local_radius"] for p in plan["planned_trials"]
        } != {1}:
            raise ValueError("this comparison requires the original uniform radii")
        points = [r["xy"] for r in packet["capture"]["attempts"] if r["status"] == "observed"]
        if not points:
            rows[name] = None
            continue
        n, d = record["minimum_squared_radius_px"]
        optimum = _threshold(Fraction(n * 10**12, d))
        rows[name] = {
            "exact_first": optimum,
            "pixels": _measure(points, 10**6),
            "millionths": _measure(points, 1),
        }
        if any(rows[name][u]["rechecked_first"] < optimum for u in ("pixels", "millionths")):
            raise ValueError("a proposed center beats the certified optimum")
    if len(rows) != 48:
        raise ValueError("assignment changed")
    observed = [v for v in rows.values() if v]
    summary = {}
    for units in ("pixels", "millionths"):
        summary[units] = {
            "does_not_cover_original": sum(
                not v[units]["covers_original_coordinates"] for v in observed
            )
        }
        for method in ("returned_first", "rechecked_first"):
            errors = [(v[units][method], v["exact_first"]) for v in observed]
            summary[units][method] = {
                "below": sum(a < b for a, b in errors),
                "above": sum(a > b for a, b in errors),
                "equal": sum(a == b for a, b in errors),
                "range": [min(a - b for a, b in errors), max(a - b for a, b in errors)],
                "planned_disagreements": sum(
                    (a <= t) != (b <= t) for a, b in errors for t in (500000, 1000000)
                ),
            }
    return {"opencv": cv2.__version__, "numpy": np.__version__, "summary": summary, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = run(args.inputs, args.results)
    print(json.dumps(result["summary"], indent=2))
    if args.out:
        with args.out.open("x") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
    elif result != json.loads((args.results / "opencv.json").read_bytes()):
        raise ValueError("OpenCV results differ from the stored platform")


if __name__ == "__main__":
    main()
