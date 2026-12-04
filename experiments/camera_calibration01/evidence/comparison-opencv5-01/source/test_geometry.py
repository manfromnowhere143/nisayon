"""Constructed controls; these tests do not establish physical calibration."""

import cv2
import numpy as np
import pytest

from .geometry import metric_box_check, project_brown, transport_intrinsics

K = np.array([[500.0, 0, 320], [0, 510, 240], [0, 0, 1]])


@pytest.mark.parametrize("count", [4, 5, 8, 12])
def test_independent_projection_matches_native(count):
    rng = np.random.default_rng(20261204)
    points = rng.uniform(-0.5, 0.5, (80, 3))
    points[:, 2] += 1.5
    distortion = rng.uniform(-0.02, 0.02, count)
    native = cv2.projectPoints(points, np.zeros(3), np.zeros(3), K, distortion)[0].reshape(-1, 2)
    np.testing.assert_allclose(project_brown(points, K, distortion), native, rtol=0, atol=1e-10)


def test_scale_ambiguity_needs_an_external_reference():
    points = np.array([[0.1, 0.2, 1.0], [0.2, -0.1, 1.5]])
    np.testing.assert_allclose(
        project_brown(points * 1.02, K, np.zeros(4)), project_brown(points, K, np.zeros(4))
    )
    assert metric_box_check(points[0] * 1.02, None, None, 0.001)["status"] == "unresolved"
    assert (
        metric_box_check(points[0] * 1.02, points[0] - 0.0001, points[0] + 0.0001, 0.001)["status"]
        == "rejected"
    )


def test_pixel_center_transport_and_naive_scaling():
    points = np.array([[0.1, 0.2, 1.0], [0.2, -0.1, 1.5]])
    s = np.array([0.5, 0.75])
    b = (s - 1) / 2 - [10, 20]
    transported = transport_intrinsics(K, scale=s, offset=b)
    q = project_brown(points, K, np.zeros(4))
    np.testing.assert_allclose(project_brown(points, transported, np.zeros(4)), q * s + b)
    naive = transport_intrinsics(K, scale=s, offset=[-10, -20])
    assert np.max(np.abs(project_brown(points, naive, np.zeros(4)) - (q * s + b))) == 0.25


@pytest.mark.parametrize(
    "point", [[0, 0, 0], [0, 0, -1], [np.nan, 0, 1], [np.inf, 0, 1], [True, False, True]]
)
def test_invalid_points_refuse(point):
    with pytest.raises(ValueError):
        project_brown([point], K, np.zeros(4))


def test_rational_pole_refuses():
    with pytest.raises(ValueError):
        project_brown([[1.0, 0, 1]], K, [0, 0, 0, 0, 0, -1, 0, 0])


@pytest.mark.parametrize(
    "estimate,low,high,limit,expected",
    [
        ([0, 0, 0], [-1, 0, 0], [1, 0, 0], 1, "supported"),
        ([0, 0, 0], [1, 0, 0], [2, 0, 0], 1, "unresolved"),
        ([0, 0, 0], [2, 0, 0], [3, 0, 0], 1, "rejected"),
        ([0, 0, 0], [0, 0, 0], [0, 0, 0], 0, "supported"),
        ([0, 0, 0], None, None, 1, "unresolved"),
    ],
)
def test_exact_reference_decision(estimate, low, high, limit, expected):
    assert metric_box_check(estimate, low, high, limit)["status"] == expected


@pytest.mark.parametrize(
    "low,high,limit",
    [
        (None, [1, 1, 1], 1),
        ([1, 0, 0], [0, 0, 0], 1),
        ([0, 0, 0], [1, 1, 1], True),
        ([0, 0, 0], [1, 1, 1], -1),
        ([0, 0, 0], [1, 1, 1], np.nan),
    ],
)
def test_bad_reference_refuses(low, high, limit):
    with pytest.raises(ValueError):
        metric_box_check([0, 0, 0], low, high, limit)
