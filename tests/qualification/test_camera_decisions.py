"""Offline displacement controls. No measurements of a physical object."""

from itertools import product

import pytest

from examples.qualification.decision_review import camera
from nisayon.engine.io import digest


def value(lo=None, hi=None):
    return {
        "status": "observed" if lo is not None else "sensor_invalid",
        "lower_um": lo,
        "upper_um": hi,
    }


def panel():
    p = dict(
        kind="demonstration",
        frame="fixture",
        limit_um=100,
        methods={
            k: digest(k)
            for k in (
                "region",
                "support",
                "detector",
                "fits",
                "inverse",
                "reference",
                "bounds",
                "schedule",
            )
        },
        train=["t0", "t1"],
        validation=["v1", "v2"],
        test=["a", "b", "c"],
    )
    cal = dict(
        plan=camera.commit(p),
        captures={k: digest(k) for k in p["train"] + p["validation"]},
        models={
            name: dict(
                fit=digest(name),
                certificate=digest([name]),
                coverage=coverage,
                residuals={"v1": err, "v2": 1},
            )
            for name, coverage, err in zip(
                camera.FITS, ("unique", "unique", "invalid"), (3, 2, 1), strict=True
            )
        },
    )
    selection = digest(camera.select(p, cal, cal["plan"]))
    trials = {}
    ref = {}
    for k in p["test"]:
        trials[k] = dict(
            capture=digest(k),
            readings=dict(
                brown4=value(99, 101), constrained=value(101, 130), flexible=value(95, 100)
            ),
        )
        ref[k] = dict(capture=digest(["independent", k]), reading=value(111, 117))
    return p, cal, dict(selection=selection, trials=trials), ref


def run(p, cal, pred, ref):
    pin = camera.freeze(p, cal, pred["selection"], pred)
    return camera.score(p, cal, pred, pin, ref)


def test_rms_and_region_choose_different_fits():
    r = run(*panel())
    assert r["selection"]["arms"] == dict(
        rms="flexible", region="constrained", brown4="brown4", constrained="constrained"
    )
    assert r["counts"]["brown4"]["abstained_overlap"] == 3
    assert r["counts"]["rms"]["false_accept"] == 3
    assert r["counts"]["region"]["correct"] == 3
    assert r["survives_all_reference_completions"]


def test_bad_reference_can_reverse_result():
    p, cal, pred, ref = panel()
    ref["b"]["reading"] = value(98, 101)
    ref["c"]["reading"] = value()
    r = run(p, cal, pred, ref)
    assert r["meets_count_rule"] and not r["survives_all_reference_completions"]
    assert r["counts"]["region"]["ambiguous_reference"] == 2
    assert r["worst_region_minus_rms"] == {"wrong": 1, "correct": -1, "false_accept": -1}
    # Check the additive bound against all joint truth assignments.
    for b, c in product((value(99, 100), value(101, 102)), repeat=2):
        ref["b"]["reading"], ref["c"]["reading"] = b, c
        counts = run(p, cal, pred, ref)["counts"]
        assert counts["region"]["wrong"] - counts["rms"]["wrong"] <= 1


def test_detection_failures_and_all_abstentions_are_visible():
    p, cal, pred, ref = panel()
    for t in pred["trials"].values():
        t["readings"]["constrained"] = value()
    r = run(p, cal, pred, ref)
    assert r["counts"]["region"]["abstained_sensor_invalid"] == 3
    assert not r["survives_all_reference_completions"]
    for row in ref.values():
        row["reading"] = value(70, 101)
    assert not run(p, cal, pred, ref)["meets_count_rule"]


def test_equal_error_tie_missing_view_and_no_covered_fit():
    p, cal, pred, ref = panel()
    for model in cal["models"].values():
        model["coverage"] = "unknown"
        model["residuals"]["v1"] = 1
    assert camera.select(p, cal, cal["plan"])["arms"]["rms"] == "brown4"
    cal["models"]["brown4"]["residuals"]["v2"] = None
    s = camera.select(p, cal, cal["plan"])
    assert s["arms"]["rms"] == "constrained" and s["arms"]["region"] is None
    pred["selection"] = digest(s)
    assert run(p, cal, pred, ref)["counts"]["region"]["abstained_no_eligible_fit"] == 3


def test_lower_error_can_be_the_right_choice():
    p, cal, pred, ref = panel()
    for row in ref.values():
        row["reading"] = value(95, 100)
    r = run(p, cal, pred, ref)
    assert not r["meets_count_rule"]
    assert r["counts"]["rms"]["correct"] == 3 and r["counts"]["region"]["wrong"] == 3


@pytest.mark.parametrize(
    "bad",
    [
        "training",
        "selection",
        "reference",
        "bounds",
        "boolean",
        "reuse",
        "change",
        "missing",
        "hidden",
    ],
)
def test_no_replacement_or_reuse(bad):
    p, cal, pred, ref = panel()
    pin = camera.freeze(p, cal, pred["selection"], pred)
    a = pred["trials"]["a"]
    if bad == "training":
        p["train"].append("a")
    if bad == "selection":
        cal["models"]["flexible"]["coverage"] = "unique"
    if bad == "reuse":
        a["capture"] = cal["captures"]["v1"]
    if bad == "reference":
        ref["b"]["capture"] = a["capture"]
    if bad == "bounds":
        a["readings"]["constrained"] = value(99, 10)
    if bad == "boolean":
        a["readings"]["flexible"] = value(False, 1)
    if bad == "change":
        a["readings"]["brown4"] = value(0, 0)
    if bad == "missing":
        del ref["b"]
    if bad == "hidden":
        a["readings"]["flexible"]["status"] = "occluded"
    with pytest.raises(ValueError):
        camera.score(p, cal, pred, pin, ref)
