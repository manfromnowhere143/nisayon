"""Adverse packet controls: omissions, duplication and plausible wrong results."""

import copy
import math
import statistics
from pathlib import Path

import numpy as np
import pytest

from .verify import audit_assignment, read, verify

EVIDENCE = Path(__file__).parent / "evidence"


def test_summary_matches_all_audited_trials():
    rows = read(EVIDENCE / "summary.json")["rows"]
    keys = []
    for name in ("comparison-01", "comparison-opencv5-01"):
        packet = read(EVIDENCE / name / "run.json")
        report = verify(EVIDENCE / "input", EVIDENCE / "detection-01", EVIDENCE / name)
        for method in dict.fromkeys(t["method"] for t in report["trials"]):
            trials = [t for t in report["trials"] if t["method"] == method]
            key = (packet["profile"], method)
            keys.append(key)
            result = next(r for r in rows if (r["profile"], r["method"]) == key)
            values = [r for t in trials for r in t["validation_image_rms_px"]]
            assert result["fits"] == 3
            assert result["evaluated_validation_images"] == 12
            assert result["failed_validation_images"] == 1
            assert result["validation_rms_px"] == math.sqrt(
                sum(x * x for x in values) / len(values)
            )
            assert result["validation_max_image_rms_px"] == max(values)
            assert result["median_fit_ms"] == statistics.median(t["fit_ms"] for t in trials)
            assert (
                abs(
                    result["training_corner_weighted_rms_px"]
                    - math.sqrt(sum(t["training_rms_px"] ** 2 for t in trials) / 3)
                )
                < 1e-14
            )
    assert [(r["profile"], r["method"]) for r in rows] == keys


@pytest.mark.parametrize("profile", ["comparison-01", "comparison-opencv5-01"])
def test_complete_retained_comparison(profile):
    report = verify(EVIDENCE / "input", EVIDENCE / "detection-01", EVIDENCE / profile)
    assert report["detected_images"] == 12
    assert report["checked_validation_poses"] == (144 if profile == "comparison-01" else 72)


@pytest.mark.parametrize(
    "change",
    [
        "omit_trial",
        "duplicate_trial",
        "omit_failed_image",
        "reuse_validation_for_training",
        "promote_metric",
        "unknown_native_model",
        "wrong_native_parameter_count",
    ],
)
def test_assignment_tampering_refuses(change):
    detection = read(EVIDENCE / "detection-01/corners.json")
    packet = read(EVIDENCE / "comparison-01/run.json")
    if change == "omit_trial":
        packet["trials"].pop()
    elif change == "duplicate_trial":
        packet["trials"][-1] = copy.deepcopy(packet["trials"][0])
    elif change == "omit_failed_image":
        packet["trials"][0]["validation"] = [
            r for r in packet["trials"][0]["validation"] if r["id"] != "left11.jpg"
        ]
    elif change == "reuse_validation_for_training":
        packet["trials"][0]["training_used"].append("left01.jpg")
    elif change == "unknown_native_model":
        packet["trials"][-1]["model"]["lensmodel"] = "LENSMODEL_SPLINED_STEREOGRAPHIC"
    elif change == "wrong_native_parameter_count":
        packet["trials"][-1]["model"]["intrinsics"].pop()
    else:
        packet["trials"][0]["metric_qualification"]["status"] = "supported"
    with pytest.raises(ValueError):
        audit_assignment(detection, packet)


def test_duplicate_json_refuses(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text('{"metric": "unresolved", "metric": "supported"}')
    with pytest.raises(ValueError):
        read(p)


def test_common_rigid_frame_cancels_but_scale_does_not():
    # Constructed geometry, not a claim that independently fitted poses share error.
    object_pose = np.eye(4)
    object_pose[:3, 3] = [0.1, 0.2, 1.0]
    gripper_pose = np.eye(4)
    gripper_pose[:3, 3] = [0.11, 0.2, 1.0]
    common = np.array([[0.0, -1, 0, 0.3], [1, 0, 0, -0.1], [0, 0, 1, 0.2], [0, 0, 0, 1]])
    relative = np.linalg.inv(gripper_pose) @ object_pose
    changed = np.linalg.inv(common @ gripper_pose) @ (common @ object_pose)
    np.testing.assert_allclose(changed, relative, atol=1e-15)
    scaled_object, scaled_gripper = object_pose.copy(), gripper_pose.copy()
    scaled_object[:3, 3] *= 1.02
    scaled_gripper[:3, 3] *= 1.02
    scaled = np.linalg.inv(scaled_gripper) @ scaled_object
    np.testing.assert_allclose(scaled[:3, 3], relative[:3, 3] * 1.02, atol=1e-15)
    assert abs(scaled[0, 3] - relative[0, 3]) > 0.00019
