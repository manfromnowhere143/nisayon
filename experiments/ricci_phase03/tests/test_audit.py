"""Adverse controls for the separately implemented trace audit."""

from copy import deepcopy

from experiments.ricci_phase03.audit import check_clock, command_difference


def trace():
    # Deliberately specified records, without invoking the producer clock.
    rows = [{"tick": i, "t": i * 0.02, "estimate": None} for i in range(304)]
    for i in (299, 300, 301, 302, 303):
        phase = 299 if i < 302 else i - 2
        wait = i - 299 if i < 301 else 2
        confirmed = i >= 301
        rows[i].update(
            observation={"foot_wrench": [[0, 0, 21]]},
            estimate={
                "contact_reliable": [True],
                "task_phase_s": phase / 50,
                "landing_wait_s": wait / 50,
                "command_prediction_time_s": i * 0.02 + 0.02,
                "phase_clock": {
                    "phase_tick": phase,
                    "target_tick": phase + 1 if confirmed else 299,
                    "wait_ticks": wait,
                    "confirmations": min(3, i - 298),
                    "confirmed": confirmed,
                    "latch_contact": i == 301,
                },
            },
        )
    return rows


def test_independent_clock_audit_and_wrong_future_refusal():
    rows = trace()
    assert check_clock(rows)["errors"] == []
    assert check_clock(rows)["latch_ticks"] == [301]
    bad = deepcopy(rows)
    bad[299]["estimate"]["phase_clock"]["target_tick"] = 300
    assert check_clock(bad)["errors"][0]["reason"] == "sampled_transition"


def test_insufficient_support_and_missing_update_cannot_confirm():
    for mutation in ("force", "gap", "missing_clock"):
        rows = trace()
        if mutation == "force":
            rows[300]["observation"]["foot_wrench"][0][2] = 20
        elif mutation == "gap":
            rows[300]["estimate"] = None
        else:
            del rows[300]["estimate"]["phase_clock"]
        assert check_clock(rows)["errors"]


def test_truncated_command_prefix_never_claims_equal_horizons():
    row = {"command": {"torque_nm": [1]}, "applied_command": {"torque_nm": [0]}}
    result = command_difference([row, row], [row])
    assert result["rows"] == [2, 1]
    assert result["common_rows"] == 1
    assert result["command"]["max_abs_torque_difference_nm"] == 0
