"""Recompute retained results without fitting; check every assigned trial."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from .geometry import finite_array, project_brown

EXPECTED = [f"left{i:02d}.jpg" for i in range(1, 15) if i != 10]
METHODS = ["opencv_brown4", "opencv_brown5", "opencv_rational8"]
MRCAL = ["mrcal_opencv8", "mrcal_opencv12", "mrcal_spline"]


def require(value, reason):
    if not value:
        raise ValueError(reason)


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    return json.loads(
        path.read_bytes(),
        object_pairs_hook=pairs,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError("nonfinite JSON")),
    )


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def transform(pose):
    """Explicit axis-angle rotation, separate from the producer's Rodrigues call."""
    p = finite_array(pose, (6,))
    angle = np.linalg.norm(p[:3])
    if angle == 0:
        rotation = np.eye(3)
    else:
        x, y, z = p[:3] / angle
        skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
        rotation = np.eye(3) + math.sin(angle) * skew + (1 - math.cos(angle)) * (skew @ skew)
    points = np.array([[x, y, 0.0] for y in range(6) for x in range(9)])
    return points @ rotation.T + p[3:]


def project(model, points):
    require(np.all(points[:, 2] > 0), "nonpositive depth")
    if model["kind"] == "brown":
        return project_brown(points, model["K"], model["distortion"])
    a = finite_array(model["intrinsics"])
    if "OPENCV" in model["lensmodel"]:
        k = [[a[0], 0, a[2]], [0, a[1], a[3]], [0, 0, 1]]
        return project_brown(points, k, a[4:])
    import mrcal

    return finite_array(mrcal.project(points, model["lensmodel"], a))


def near(actual, recorded, tolerance=1e-6):
    require(
        math.isfinite(float(recorded)) and abs(actual - recorded) <= tolerance,
        "recorded residual mismatch",
    )


def audit_assignment(detection, packet):
    images = detection["images"]
    require([r["id"] for r in images] == EXPECTED, "image assignment mismatch")
    require([r["fold"] for r in images] == [i % 3 for i in range(13)], "fold assignment mismatch")
    require(
        detection["grid"] == [9, 6]
        and detection["square_spacing"] == 1
        and detection["unit"] == "unqualified_target_square",
        "geometry contract mismatch",
    )
    require(packet["profile"] in {"opencv4_mrcal", "opencv5"}, "unknown profile")
    methods = METHODS + MRCAL if packet["profile"] == "opencv4_mrcal" else METHODS
    require(
        [(r["method"], r["fold"]) for r in packet["trials"]]
        == [(m, f) for m in methods for f in range(3)],
        "trial assignment mismatch",
    )
    for trial in packet["trials"]:
        fold = trial["fold"]
        train = [r for r in images if r["fold"] != fold]
        valid = [r for r in images if r["fold"] == fold]
        require(
            trial["training_assigned"] == [r["id"] for r in train], "training assignment mismatch"
        )
        require(
            trial["training_used"] == [r["id"] for r in train if r["status"] == "detected"],
            "training subset mismatch",
        )
        require(
            trial["validation_assigned"] == [r["id"] for r in valid],
            "validation assignment mismatch",
        )
        require(
            trial["metric_qualification"]["status"] == "unresolved", "unsupported metric promotion"
        )
        require(trial["status"] in {"fitted", "invalid"}, "unknown trial status")
        if trial["status"] == "fitted":
            model = trial["model"]
            method = trial["method"]
            finite_array(model["poses"], (len(trial["training_used"]), 6))
            if method in METHODS:
                require(model["kind"] == "brown", "wrong model family")
                finite_array(model["K"], (3, 3))
                finite_array(
                    model["distortion"],
                    ({"opencv_brown4": 4, "opencv_brown5": 5, "opencv_rational8": 8}[method],),
                )
            else:
                # Refuse malformed native model configurations before calling mrcal.
                lens, count = {
                    "mrcal_opencv8": ("LENSMODEL_OPENCV8", 12),
                    "mrcal_opencv12": ("LENSMODEL_OPENCV12", 16),
                    "mrcal_spline": (
                        "LENSMODEL_SPLINED_STEREOGRAPHIC_order=3_Nx=8_Ny=6_fov_x_deg=90",
                        100,
                    ),
                }[method]
                require(
                    model["kind"] == "mrcal" and model["lensmodel"] == lens,
                    "unsupported native model configuration",
                )
                parameters = finite_array(model["intrinsics"], (count,))
                require(np.all(parameters[:2] > 0), "nonpositive native focal length")
            require(
                [r["id"] for r in trial["validation"]] == [r["id"] for r in valid],
                "missing or duplicated validation image",
            )


def verify(input_dir, detection_dir, run_dir):
    manifest = read(input_dir / "manifest.json")
    require([r["name"] for r in manifest["images"]] == EXPECTED, "manifest assignment mismatch")
    detection = read(detection_dir / "corners.json")
    require(
        sha(input_dir / "manifest.json") == detection["manifest_sha256"],
        "manifest binding mismatch",
    )
    require(
        sha(detection_dir / "detect-at-execution.py") == detection["source_sha256"],
        "detector source mismatch",
    )
    for source, row in zip(manifest["images"], detection["images"], strict=True):
        require(
            source["name"] == row["id"] and row["size"] == detection["imager_size"],
            "image identity or size mismatch",
        )
        raw = (input_dir / source["name"]).read_bytes()
        require(
            len(raw) == source["bytes"]
            and hashlib.sha256(raw).hexdigest() == source["sha256"] == row["image_sha256"],
            "image bytes mismatch",
        )
        require(
            hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == source["git_blob"],
            "upstream blob mismatch",
        )
        require(row["status"] in {"detected", "not_detected"}, "unknown detection status")
        if row["status"] == "detected":
            finite_array(row["corners"], (54, 2))
        else:
            require(row["corners"] is None, "failed detection has corners")
    packet = read(run_dir / "run.json")
    require(
        sha(detection_dir / "corners.json")
        == sha(run_dir / "corners.json")
        == packet["detection_sha256"],
        "detection binding mismatch",
    )
    for name, digest in packet["sources"].items():
        require(
            not Path(name).is_absolute() and ".." not in Path(name).parts,
            "source path escapes packet",
        )
        require(sha(run_dir / "source" / name) == digest, "executed source mismatch")
    audit_assignment(detection, packet)
    rows = {r["id"]: r for r in detection["images"]}
    checked_poses = 0
    summary = []
    for trial in packet["trials"]:
        if trial["status"] != "fitted":
            summary.append(
                {
                    "method": trial["method"],
                    "fold": trial["fold"],
                    "status": trial["status"],
                    "reason": trial["reason"],
                }
            )
            continue
        model = trial["model"]
        errors = []
        for name, pose in zip(trial["training_used"], model["poses"], strict=True):
            points = transform(pose)
            prediction = project(model, points)
            require(
                float(np.max(np.abs(project(model, points * 1.02) - prediction))) <= 1e-8,
                "scale ambiguity check failed",
            )
            errors.append(prediction - rows[name]["corners"])
        near(
            float(np.sqrt(np.mean(np.sum(np.array(errors) ** 2, axis=2)))), trial["training_rms_px"]
        )
        validation = []
        for result in trial["validation"]:
            row = rows[result["id"]]
            if row["status"] == "not_detected":
                require(result["status"] == "not_detected", "failed acquisition disappeared")
                continue
            require(result["status"] in {"evaluated", "invalid"}, "unknown validation status")
            if result["status"] == "invalid":
                continue
            require(
                result["physical_pose_qualification"] == "unresolved",
                "unsupported physical pose promotion",
            )
            require(len(result["hypotheses"]) == 2, "missing planar initial hypothesis")
            successful = []
            for hypothesis in result["hypotheses"]:
                if hypothesis["status"] != "converged":
                    continue
                residual = project(model, transform(hypothesis["pose"])) - row["corners"]
                rms = float(np.sqrt(np.mean(np.sum(residual**2, axis=1))))
                near(rms, hypothesis["rms_px"])
                near(float(np.linalg.norm(residual, axis=1).max()), hypothesis["maximum_px"])
                successful.append(hypothesis)
                checked_poses += 1
            require(bool(successful), "evaluated image has no valid pose")
            require(
                result["best"] == min(successful, key=lambda r: r["rms_px"]), "best pose mismatch"
            )
            validation.append(result["best"]["rms_px"])
        check = trial["projection_check"]
        require(check["scale_invariance_max_px"] <= 1e-8, "recorded scale check failed")
        if check["status"] == "compared":
            require(
                check["scalar_projection_max_difference_px"] <= 1e-8,
                "scalar projection check failed",
            )
        summary.append(
            {
                "method": trial["method"],
                "fold": trial["fold"],
                "status": "audited",
                "training_rms_px": trial["training_rms_px"],
                "validation_image_rms_px": validation,
                "fit_ms": model["fit_ms"],
                "metric_qualification": "unresolved",
            }
        )
    return {
        "status": "passed_bounded_audit",
        "run_sha256": sha(run_dir / "run.json"),
        "profile": packet["profile"],
        "assigned_images": 13,
        "detected_images": sum(r["status"] == "detected" for r in detection["images"]),
        "checked_validation_poses": checked_poses,
        "trials": summary,
        "limits": "No optimizer rerun; scalar Brown checker; native mrcal spline projection; no physical truth or uncertainty coverage verification.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--detection", type=Path, required=True)
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    result = verify(a.input, a.detection, a.run)
    with a.out.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in result.items() if k != "trials"}))


if __name__ == "__main__":
    main()
