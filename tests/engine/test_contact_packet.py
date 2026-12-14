"""Archived decisions and synthetic intake controls. No actuator or producer."""

import copy
from pathlib import Path

import pytest

from nisayon.engine.io import decode_json, digest


@pytest.fixture(autouse=True)
def examples(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))


def test_rederive_review_and_negative_controls():
    from examples.qualification.contact_transition.review import PACKET, recompute

    result = recompute(PACKET)
    assert result["total_returned"] == 227
    assert result["confirmation"] == "unresolved"
    assert result["last_observation"]["tick"] == 333
    assert result["interrupted_native_attempts"] == 1
    assert [v["outcome"] for v in result["live"]] == [
        "supported",
        "supported",
        "rejected",
        "unresolved",
    ]
    assert all(not r["disagreements"] for r in result["comparison"].values())
    assert result["transfer"]["software"]["fixture"]["status"] == "outside_envelope"
    assert all(r["admitted"] and r["over_20_ms"] for r in result["strict"])
    assert all(not r["admitted"] for r in result["deadline"])
    with pytest.raises(ValueError, match="index"):
        recompute(PACKET, "a" * 64)


def test_solved_status_never_overrides_a_bad_row():
    from examples.qualification.contact_transition.guard_review import normalized

    sample = {
        "A": [[1] + [0] * 58 for _ in range(110)],
        "lower": [None] * 110,
        "upper": [1.0] * 110,
    }
    assert normalized(sample, [1.002] + [0.0] * 58) == pytest.approx(2.0)
    sample["upper"] = [2.0] * 110
    sample["upper"][-30] = 1.0
    assert normalized(sample, [1.002] + [0.0] * 58) == pytest.approx(0.2)


@pytest.fixture
def pilot():
    from examples.qualification.pad_pilot.review import HERE

    plan, observations = (
        decode_json((HERE / name).read_bytes()) for name in ("plan.json", "observations.json")
    )
    plan["apparatus"] = dict.fromkeys(plan["apparatus"], "authored instrument")
    plan["apparatus"].update(calibration_sha256="1" * 64, reference_calibration_sha256="2" * 64)
    plan["bounds"] = dict.fromkeys(plan["bounds"], 0)
    plan["bounds"].update(relative_speed_um_s=5, exposure_and_skew_ns=100, basis_sha256="3" * 64)
    plan["limits"] = dict.fromkeys(plan["limits"], 10)
    plan["gauge_trial_ids"] = ["a", "b"]
    plan["installation_plan"] = [
        dict(
            installation_id="one",
            condition="unchanged",
            trial_ids=["c", "d"],
            configuration_sha256="4" * 64,
        )
    ]
    observations.update(
        plan_sha256=digest(plan), reference=dict(lower=0, upper=0, raw_sha256="5" * 64)
    )

    def row(i):
        return dict(trial_id=i, before_um=1, after_um=1, status="observed", raw_sha256=i * 64)

    observations["gauge"] = [row("a"), row("b")]
    observations["installations"] = [
        dict(
            installation_id="one",
            configuration_sha256="4" * 64,
            record_sha256="6" * 64,
            wear_and_carryover="synthetic",
            setdown="observed",
            reading=row(x),
        )
        for x in ("c", "d")
    ]
    return plan, observations


def test_blank_pilot_is_unresolved():
    from examples.qualification.pad_pilot.review import HERE, inspect

    record = inspect(
        *(decode_json((HERE / name).read_bytes()) for name in ("plan.json", "observations.json"))
    )
    assert record["status"] == "unresolved" and not record["measurements"]


def test_synthetic_pilot_controls(pilot):
    from examples.qualification.pad_pilot.review import inspect

    plan, obs = pilot
    out = inspect(plan, obs)
    assert out["status"] == "records_complete" and out["physical_decision"] == "unresolved"
    assert out["per_endpoint_timing_um"] == 1 and out["pair_bound_um"] == 4
    for key in ("gauge", "installations"):
        fewer = copy.deepcopy(obs)
        fewer[key].pop()
        assert inspect(plan, fewer)["status"] == "unresolved"
    obs["installations"][0]["setdown"] = "failed"
    assert inspect(plan, obs)["status"] == "unresolved"
    plan["bounds"]["drift_um"] = 7
    with pytest.raises(ValueError, match="plan changed"):
        inspect(plan, obs)
    obs["plan_sha256"] = digest(plan)
    assert "gauge and discrimination bound" in inspect(plan, obs)["missing"]


def test_mismatched_installation(pilot):
    from examples.qualification.pad_pilot.review import inspect

    plan, obs = pilot
    obs["installations"][0]["installation_id"] = "other"
    with pytest.raises(ValueError, match="installation"):
        inspect(plan, obs)


@pytest.mark.parametrize("pair", [(0, 1), (1, 2), (2, 4), (3, 4)])
def test_one_capture_does_not_count_as_two_readings(pilot, pair):
    from examples.qualification.pad_pilot.review import inspect

    plan, obs = pilot
    readings = [obs["reference"], *obs["gauge"], *(r["reading"] for r in obs["installations"])]
    original, duplicate = pair
    readings[duplicate]["raw_sha256"] = readings[original]["raw_sha256"]
    with pytest.raises(ValueError, match="capture"):
        inspect(plan, obs)


def test_gauge_reordering_does_not_complete_the_plan(pilot):
    from examples.qualification.pad_pilot.review import inspect

    plan, obs = pilot
    obs["gauge"].reverse()
    report = inspect(plan, obs)
    assert report["status"] == "unresolved"
    assert "complete gauge order" in report["missing"]


def test_mounted_blocks_need_distinct_installation_records(pilot):
    from examples.qualification.pad_pilot.review import inspect

    plan, obs = pilot
    # A sham and restoration can share nominal configuration with the original.
    for i, condition in enumerate(("sham", "changed", "restored"), 1):
        block = copy.deepcopy(plan["installation_plan"][0])
        trial = "op" + str(i)
        block.update(installation_id=condition, trial_ids=[trial], condition=condition)
        if condition == "changed":
            block["configuration_sha256"] = "9" * 64
        plan["installation_plan"].append(block)
        attempt = copy.deepcopy(obs["installations"][0])
        attempt.update(
            installation_id=condition,
            configuration_sha256=block["configuration_sha256"],
            record_sha256=digest(["mount", i]),
        )
        attempt["reading"].update(trial_id=trial, raw_sha256=digest(["sample", i]))
        obs["installations"].append(attempt)
    obs["plan_sha256"] = digest(plan)
    assert inspect(plan, obs)["status"] == "records_complete"
    mislabeled = copy.deepcopy(plan)
    mislabeled["installation_plan"][2]["configuration_sha256"] = plan["installation_plan"][0][
        "configuration_sha256"
    ]
    with pytest.raises(ValueError, match="same configuration"):
        inspect(mislabeled, dict(obs, plan_sha256=digest(mislabeled)))
    obs["installations"][-1]["record_sha256"] = obs["installations"][0]["record_sha256"]
    with pytest.raises(ValueError, match="installation record"):
        inspect(plan, obs)
