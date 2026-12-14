"""Recheck the exposed camera assignments and compare planar decisions."""

import argparse
import hashlib
import json
import platform
from collections import Counter
from fractions import Fraction
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from experiments.camera_calibration01.verify import project, read, sha, transform, verify
from nisayon.engine.io import canonical_bytes, digest, write_json
from nisayon.instrumentation.planar import audit_planar, verify_planar

from .conventional import compare

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "experiments/camera_calibration01/evidence"
RESULTS = ROOT / "docs/experiments/results/planar-reference-2026-12-14"
RUN = "7a5fae77c0f562286b395f90e6c7cc24106ae6635122176918b7678277100fd0"
SCALE = 1_000_000


def _images(trial, images):
    for row in trial["validation"]:
        name = row["id"]
        image = images[name]
        values = [None] * 54
        if row["status"] == "evaluated":
            predicted = project(trial["model"], transform(row["best"]["pose"]))
            error = predicted - np.asarray(image["corners"])
            # Quantize the represented binary values without a second float rounding.
            values = [[round(Fraction(float(v)) * SCALE) for v in vec] for vec in error]
        elif row["status"] != "not_detected" or image["status"] != "not_detected":
            raise ValueError("unexpected validation result")
        attempts = []
        for i, xy in enumerate(values):
            attempts.append(
                {
                    "trial_id": f"{Path(name).stem}_{i:02d}",
                    "xy": xy,
                    "status": "observed" if xy is not None else "unmeasured",
                    "raw_sha256": digest({"image": image["image_sha256"], "corner": i}),
                }
            )
        yield name, attempts


def _packet(trial, block, attempts, tolerance):
    contract = {
        "measurement_identity": {
            "measurand": "projected minus detected corner",
            "unit": "micro_px",
            "frame": "image x right y down",
            "method": "retained OpenCV 5 best pose, scalar projection",
            "calibration_sha256": digest(trial["model"]),
        },
        "protocol_sha256": sha(RESULTS / "DESIGN.md"),
        "configuration_sha256": digest(
            {"run": RUN, "method": trial["method"], "fold": trial["fold"], "block": block}
        ),
        "shared_radius": SCALE // 2,
        "tolerance": tolerance,
        "planned_trials": [{"trial_id": r["trial_id"], "local_radius": 1} for r in attempts],
    }
    return {
        "schema": "nisayon.instrumentation.planar_input.v1",
        "contract": contract,
        "capture": {
            "contract_sha256": digest(contract),
            "origin": "retained_image_analysis",
            "attempts": attempts,
        },
    }


def _cases():
    folder = EVIDENCE / "comparison-opencv5-01"
    if sha(folder / "run.json") != RUN:
        raise ValueError("unexpected camera run")
    audit = verify(EVIDENCE / "input", EVIDENCE / "detection-01", folder)
    if audit["checked_validation_poses"] != 72 or audit["run_sha256"] != RUN:
        raise ValueError("historical pose audit failed")
    images = {r["id"]: r for r in read(folder / "corners.json")["images"]}
    for trial in read(folder / "run.json")["trials"]:
        groups = list(_images(trial, images))
        pooled = [row for _, block in groups for row in block]
        for block, attempts in [*groups, ("fold", pooled)]:
            for tolerance in (SCALE // 2, SCALE):
                key = f"{trial['method']}-{trial['fold']}-{block}-{tolerance}"
                yield key, _packet(trial, block, attempts, tolerance)


def _radius(free, tolerance):
    if free is None:
        return None
    p = free["minimum_power"]
    # Only for this uniform local radius. A power value itself is not a distance.
    squared = (Fraction(p["numerator"], p["denominator"]) + (tolerance + 1) ** 2) / SCALE**2
    return [squared.numerator, squared.denominator]


def _summary(records):
    result = {}
    for kind in ("image", "fold"):
        for limit in (SCALE // 2, SCALE):
            rows = [
                v
                for k, v in records.items()
                if ("-fold-" in k) == (kind == "fold") and k.endswith(f"-{limit}")
            ]
            result[f"{kind}-{limit}"] = {
                method: dict(Counter(row[method] for row in rows))
                for method in ("individual", "pairs", "ordinary", "nisayon", "reason")
            }
    return result


def study(out=None):
    start = perf_counter_ns()
    cases = dict(_cases())
    if len(cases) != 96:
        raise ValueError("incomplete block comparison")
    costs = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "verify_and_prepare_ns": perf_counter_ns() - start,
        "cases": {},
    }
    records = {}
    for key, packet in cases.items():
        timing = {}
        t = perf_counter_ns()
        raw = canonical_bytes(packet)
        pins = dict(
            contract_sha256=packet["capture"]["contract_sha256"],
            capture_sha256=hashlib.sha256(raw).hexdigest(),
        )
        timing["encode_pin_ns"] = perf_counter_ns() - t
        t = perf_counter_ns()
        ordinary = compare(packet)
        timing["ordinary_geometry_ns"] = perf_counter_ns() - t
        t = perf_counter_ns()
        report = audit_planar(raw, **pins)
        timing["audit_ns"] = perf_counter_ns() - t
        saved = canonical_bytes(report)
        t = perf_counter_ns()
        verified = verify_planar(raw, saved, **pins)
        timing["proof_review_ns"] = perf_counter_ns() - t
        free = report["unrestricted"]
        possible = None if free is None else free["feasible"]
        if (
            verified != report
            or report["status"] != ordinary["ordinary"]
            or possible != ordinary["unrestricted"]
        ):
            raise ValueError(f"disagreement on {key}")
        records[key] = {
            **ordinary,
            "nisayon": report["status"],
            "reason": report["reason"],
            "planned": report["planned"],
            "observed": report["observed"],
            "minimum_squared_radius_px": _radius(free, packet["contract"]["tolerance"]),
            "bounded_support": [w["trial_id"] for w in report["bounded"]["support"]],
            **pins,
            "report_sha256": digest(report),
        }
        costs["cases"][key] = timing
        if out is not None:
            with (out / f"{key}.json").open("xb") as stream:
                stream.write(raw)
            with (out / f"{key}.report.json").open("xb") as stream:
                stream.write(saved)
    result = {"run_sha256": RUN, "summary": _summary(records), "cases": records}
    costs["total_ns"] = perf_counter_ns() - start
    return result, costs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, help="write every input, report and measurement into a new directory"
    )
    args = parser.parse_args()
    if args.out is not None:
        args.out.mkdir(parents=True)
    result, costs = study(args.out)
    if args.out is not None:
        write_json(args.out / "results.json", result)
        write_json(args.out / "costs.json", costs)
    else:
        if canonical_bytes(result) != canonical_bytes(read(RESULTS / "results.json")):
            raise ValueError("comparison differs from the retained record")
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
