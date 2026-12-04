"""Replaceable research bindings; models are estimates, never acceptance."""

from __future__ import annotations

import time

import cv2
import numpy as np
from scipy.optimize import least_squares

from .geometry import finite_array, project_brown

OPENCV_METHODS = ("opencv_brown4", "opencv_brown5", "opencv_rational8")
MRCAL_METHODS = ("mrcal_opencv8", "mrcal_opencv12", "mrcal_spline")
SPLINE = "LENSMODEL_SPLINED_STEREOGRAPHIC_order=3_Nx=8_Ny=6_fov_x_deg=90"


def board():
    points = np.zeros((54, 3), dtype=np.float64)
    points[:, :2] = np.mgrid[0:9, 0:6].T.reshape(-1, 2)
    return points


def opencv_fit(corners, size, method):
    flags = (
        cv2.CALIB_FIX_K3
        if method == "opencv_brown4"
        else (cv2.CALIB_RATIONAL_MODEL if method == "opencv_rational8" else 0)
    )
    if method not in OPENCV_METHODS or len(corners) < 4:
        raise ValueError("declared method and at least four views required")
    result = cv2.calibrateCameraExtended(
        [board().astype(np.float32) for _ in corners],
        [np.asarray(c, dtype=np.float32) for c in corners],
        tuple(size),
        None,
        None,
        flags=flags,
        criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-10),
    )
    rms, k, distortion, rotations, translations = result[:5]
    n = 4 if method == "opencv_brown4" else 8 if method == "opencv_rational8" else 5
    k, distortion = finite_array(k, (3, 3)), finite_array(distortion.ravel()[:n])
    poses = finite_array(
        np.hstack((np.array(rotations).reshape(-1, 3), np.array(translations).reshape(-1, 3)))
    )
    if min(k[0, 0], k[1, 1]) <= 0:
        raise ValueError("nonpositive fitted focal length")
    return {
        "kind": "brown",
        "K": k,
        "distortion": distortion,
        "poses": poses,
        "solver_rms_px": float(rms),
        "std_intrinsics": result[5].ravel().tolist(),
    }


def fit(corners, size, method):
    started = time.perf_counter_ns()
    if method in OPENCV_METHODS:
        model = opencv_fit(corners, size, method)
    elif method in MRCAL_METHODS:
        import mrcal

        seed = opencv_fit(corners, size, "opencv_brown4")
        lens = {
            "mrcal_opencv8": "LENSMODEL_OPENCV8",
            "mrcal_opencv12": "LENSMODEL_OPENCV12",
            "mrcal_spline": SPLINE,
        }[method]
        intrinsics = np.zeros((1, mrcal.lensmodel_num_params(lens)))
        k = seed["K"]
        intrinsics[0, :4] = [k[0, 0], k[1, 1], k[0, 2], k[1, 2]]
        if method != "mrcal_spline":
            intrinsics[0, 4:8] = seed["distortion"]
        observations = np.ones((len(corners), 6, 9, 3), dtype=np.float64)
        observations[..., :2] = np.asarray(corners).reshape(-1, 6, 9, 2)
        inputs = dict(
            intrinsics=intrinsics,
            rt_cam_ref=np.zeros((0, 6)),
            rt_ref_frame=seed["poses"].copy(),
            observations_board=observations,
            indices_frame_camintrinsics_camextrinsics=np.column_stack(
                (np.arange(len(corners)), np.zeros(len(corners)), -np.ones(len(corners)))
            ).astype(np.int32),
            lensmodel=lens,
            imagersizes=np.array([size], dtype=np.int32),
            calibration_object_spacing=1.0,
            indices_point_camintrinsics_camextrinsics=None,
            do_optimize_intrinsics_core=True,
            do_optimize_intrinsics_distortions=True,
            do_optimize_extrinsics=False,
            do_optimize_frames=True,
            do_optimize_calobject_warp=False,
            do_apply_outlier_rejection=False,
            do_apply_regularization=method == "mrcal_spline",
        )
        stats = mrcal.optimize(**inputs)
        if not np.all(inputs["observations_board"][..., 2] == 1):
            raise ValueError("backend changed the common observation assignment")
        model = {
            "kind": "mrcal",
            "lensmodel": lens,
            "intrinsics": finite_array(intrinsics[0]),
            "poses": finite_array(inputs["rt_ref_frame"]),
            "optimization_inputs": inputs,
            "native_model": mrcal.cameramodel(optimization_inputs=inputs, icam_intrinsics=0),
            "regularization": inputs["do_apply_regularization"],
            "seed": "OpenCV Brown4 on the same training views",
            "K_seed": k,
            "solver_rms_px": float(stats["rms_reproj_error__pixels"]),
        }
        if min(intrinsics[0, :2]) <= 0:
            raise ValueError("nonpositive fitted focal length")
    else:
        raise ValueError("unknown backend")
    model["fit_ms"] = (time.perf_counter_ns() - started) / 1e6
    return model


def project(model, points):
    points = finite_array(points)
    if points.ndim != 2 or points.shape[1] != 3 or np.any(points[:, 2] <= 0):
        raise ValueError("positive-depth point matrix required")
    if model["kind"] == "brown":
        q = cv2.projectPoints(points, np.zeros(3), np.zeros(3), model["K"], model["distortion"])[
            0
        ].reshape(-1, 2)
    else:
        import mrcal

        q = mrcal.project(points, model["lensmodel"], model["intrinsics"])
    return finite_array(q, (len(points), 2))


def camera_points(pose, points=None):
    pose = finite_array(pose, (6,))
    return (board() if points is None else points) @ cv2.Rodrigues(pose[:3])[0].T + pose[3:]


def validate_pose(model, observed):
    """Retain two planar initial hypotheses; refine pose with intrinsics fixed."""
    k = model.get("K", model.get("K_seed"))
    distortion = model.get("distortion", np.zeros(4))
    candidates = cv2.solvePnPGeneric(
        board(), np.asarray(observed, dtype=np.float64), k, distortion, flags=cv2.SOLVEPNP_IPPE
    )
    results = []
    for r, t in zip(candidates[1], candidates[2], strict=True):
        seed = np.r_[r.ravel(), t.ravel()]
        try:
            solution = least_squares(
                lambda pose: (project(model, camera_points(pose)) - observed).ravel(),
                seed,
                method="lm",
                ftol=1e-11,
                xtol=1e-11,
                gtol=1e-11,
                max_nfev=400,
            )
            if not solution.success:
                raise ValueError("pose refinement did not converge")
            errors = project(model, camera_points(solution.x)) - observed
            results.append(
                {
                    "status": "converged",
                    "pose": solution.x.tolist(),
                    "rms_px": float(np.sqrt(np.mean(np.sum(errors**2, axis=1)))),
                    "maximum_px": float(np.linalg.norm(errors, axis=1).max()),
                    "nfev": solution.nfev,
                }
            )
        except (ValueError, RuntimeError) as exc:
            results.append({"status": "invalid", "reason": str(exc)})
    valid = [r for r in results if r["status"] == "converged"]
    if not valid:
        return {"status": "invalid", "hypotheses": results}
    return {
        "status": "evaluated",
        "best": min(valid, key=lambda r: r["rms_px"]),
        "hypotheses": results,
        "physical_pose_qualification": "unresolved",
    }


def independent_check(model):
    points = np.array(
        [[x, y, 1.0] for x in np.linspace(-0.4, 0.4, 9) for y in np.linspace(-0.3, 0.3, 7)]
    )
    q = project(model, points)
    if model["kind"] == "brown":
        k, d = model["K"], model["distortion"]
    elif "OPENCV" in model["lensmodel"]:
        a = model["intrinsics"]
        k, d = np.array([[a[0], 0, a[2]], [0, a[1], a[3]], [0, 0, 1]]), a[4:]
    else:
        return {
            "status": "not_independently_implemented",
            "scale_invariance_max_px": float(np.max(np.abs(project(model, points * 1.02) - q))),
        }
    return {
        "status": "compared",
        "scalar_projection_max_difference_px": float(
            np.max(np.abs(q - project_brown(points, k, d)))
        ),
        "scale_invariance_max_px": float(np.max(np.abs(project(model, points * 1.02) - q))),
    }
