"""Execute all declared development folds; preserve failed acquisitions and fits."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from .backends import (
    MRCAL_METHODS,
    OPENCV_METHODS,
    camera_points,
    fit,
    independent_check,
    project,
    validate_pose,
)
from .geometry import metric_box_check


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def uncertainty(model, size):
    if model["kind"] != "mrcal":
        return {"status": "not_computed", "reason": "no matched projection-uncertainty adapter"}
    import mrcal

    try:
        pixels = np.array(
            [[x, y] for x in np.linspace(0, size[0] - 1, 5) for y in np.linspace(0, size[1] - 1, 5)]
        )
        rays = mrcal.unproject(pixels, model["lensmodel"], model["intrinsics"], normalize=True)
        distances = [10.0, 30.0, 100.0]
        rows = []
        for distance in distances:
            std = mrcal.projection_uncertainty(
                rays * distance, model["native_model"], what="worstdirection-stdev"
            )
            if not np.isfinite(std).all() or np.any(std < 0):
                raise ValueError("invalid projection uncertainty")
            rows.append({"range_target_squares": distance, "std_px": std.tolist()})
        return {
            "status": "computed_conditional",
            "pixels": pixels.tolist(),
            "ranges": rows,
            "method": "mrcal mean-pcam; estimated pixel noise; worst-direction standard deviation",
            "premises": "correct model, sampling-noise assumptions; excludes shared scale/target/systematic error",
        }
    except (ValueError, RuntimeError, np.linalg.LinAlgError) as exc:
        return {"status": "unavailable", "reason": str(exc)}


def serial_model(model):
    skip = {"native_model", "optimization_inputs"}
    return {
        k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in model.items() if k not in skip
    }


def execute(detection, profile):
    methods = OPENCV_METHODS + MRCAL_METHODS if profile == "opencv4_mrcal" else OPENCV_METHODS
    trials = []
    for method in methods:
        for fold in range(3):
            start = time.perf_counter_ns()
            train = [r for r in detection["images"] if r["fold"] != fold]
            validation = [r for r in detection["images"] if r["fold"] == fold]
            detected = [r for r in train if r["status"] == "detected"]
            trial = {
                "method": method,
                "fold": fold,
                "training_assigned": [r["id"] for r in train],
                "training_used": [r["id"] for r in detected],
                "validation_assigned": [r["id"] for r in validation],
                "metric_qualification": metric_box_check([0, 0, 0], None, None, 0.001),
            }
            try:
                model = fit(
                    [np.array(r["corners"]) for r in detected], detection["imager_size"], method
                )
                residuals = [
                    project(model, camera_points(pose)) - np.array(row["corners"])
                    for row, pose in zip(detected, model["poses"], strict=True)
                ]
                trial.update(
                    status="fitted",
                    model=serial_model(model),
                    training_rms_px=float(
                        np.sqrt(np.mean(np.sum(np.array(residuals) ** 2, axis=2)))
                    ),
                    projection_check=independent_check(model),
                    uncertainty=uncertainty(model, detection["imager_size"]),
                )
                trial["validation"] = [
                    {
                        "id": row["id"],
                        **(
                            validate_pose(model, np.array(row["corners"]))
                            if row["status"] == "detected"
                            else {
                                "status": "not_detected",
                                "physical_pose_qualification": "unresolved",
                            }
                        ),
                    }
                    for row in validation
                ]
            except (ValueError, RuntimeError, cv2.error, np.linalg.LinAlgError) as exc:
                trial.update(status="invalid", reason=f"{type(exc).__name__}: {exc}")
            trial["fit_and_validation_ms"] = (time.perf_counter_ns() - start) / 1e6
            trials.append(trial)
            print(
                json.dumps({"method": method, "fold": fold, "status": trial["status"]}), flush=True
            )
    return trials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--detection", type=Path, required=True)
    parser.add_argument("--profile", choices=("opencv4_mrcal", "opencv5"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    source_dir = Path(__file__).parent
    sources = sorted(source_dir.glob("*.py")) + [
        source_dir / "CONTRACT.md",
        source_dir / "pyproject.toml",
        source_dir / "uv.lock",
        source_dir / "opencv5/pyproject.toml",
        source_dir / "opencv5/uv.lock",
    ]
    bindings = {str(p.relative_to(source_dir)): digest(p) for p in sources}
    for source in sources:
        target = args.out / "source" / source.relative_to(source_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    raw = args.detection.read_bytes()
    (args.out / "corners.json").write_bytes(raw)
    detection = json.loads(raw)
    cv2.setNumThreads(1)
    start = time.perf_counter_ns()
    trials = execute(detection, args.profile)
    for path, sha in bindings.items():
        if digest(source_dir / path) != sha:
            raise ValueError("executing source changed during run")
    packages = ["opencv-python-headless", "numpy", "scipy"] + (
        ["mrcal"] if args.profile == "opencv4_mrcal" else []
    )
    packet = {
        "schema": "nisayon.camera_calibration01.run.v1",
        "profile": args.profile,
        "detection_sha256": hashlib.sha256(raw).hexdigest(),
        "sources": bindings,
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "versions": {p: importlib.metadata.version(p) for p in packages},
            "opencv_threads": cv2.getNumThreads(),
            "thread_env": {
                k: os.environ.get(k)
                for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
            },
        },
        "total_ms": (time.perf_counter_ns() - start) / 1e6,
        "trials": trials,
    }
    write(args.out / "run.json", packet)


if __name__ == "__main__":
    main()
