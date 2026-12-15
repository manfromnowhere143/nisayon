"""The tolerance governs observed holds, even if a plan cannot resolve all cases."""

import hashlib
import json
from fractions import Fraction as Q
from pathlib import Path

import pytest

from nisayon.engine.io import canonical_bytes, digest
from nisayon.instrumentation.__main__ import main
from nisayon.instrumentation.hold import MAX_SLOTS, audit_hold, verify_hold

DATA = Path(__file__).resolve().parents[2] / "docs/reviews/hold-2026-12-15"
CONTRACT = "3ca55f39b0939dae72e3060bb5632254a03690a4a701bbcf30efa25c72421b60"
CAPTURE = "d3d09a4a6c4110b22bda7323ea34a97a60b454cac2e16cc876e3ee477bac2f97"
PLAN = "fd27e100aaee412880d457a690a2c1161ae3cf71529df77a8e7a382462b0b1f3"


def number(obj):
    return Q(obj["numerator"], obj["denominator"])


def packet(values=None, **changes):
    p = json.loads((DATA / "capture.json").read_bytes())
    c = p["contract"]
    c.update(changes)
    if values is None:
        p["capture"] = None
    else:
        p["capture"].update(
            contract_sha256=digest(c),
            attempts=[
                dict(
                    slot=i,
                    status="missing" if y is None else "observed",
                    value=y,
                    time_ns=list(c["windows_ns"][i]) if y is not None else None,
                    raw_sha256=digest(i) if y is not None else None,
                )
                for i, y in enumerate(values)
            ],
        )
    return p


def assess(p):
    return audit_hold(
        canonical_bytes(p), contract_sha256=digest(p["contract"]), capture_sha256=digest(p)
    )


def test_published_witness_fits_both_histories():
    for name, pin in [("plan", PLAN), ("capture", CAPTURE)]:
        raw = (DATA / (name + ".json")).read_bytes()
        pins = dict(contract_sha256=CONTRACT, capture_sha256=pin)
        report = audit_hold(raw, **pins)
        assert report == verify_hold(raw, canonical_bytes(report), **pins)
        assert report["physical_decision"] == "unresolved"
        plan = report["plan"]
        assert not plan["meets_resolution"]
        assert number(plan["max_indistinguishable_peak_difference"]) == 25
        if name == "plan":
            assert report["status"] == "plan_insufficient" and "peak" not in report
            continue
        assert report["status"] == "unresolved"
        peak = report["peak"]
        assert (number(peak["minimum"]), number(peak["maximum"])) == (30, 55)
        assert number(peak["peak_at_ns"]) == 0
        # Both histories produce 32 at every surviving reading within error 2.
        for x in peak["sample_times_ns"].values():
            assert abs(max(Q(55) - number(x) / 10**6, 34) - 32) <= 2 and abs(30 - 32) <= 2


def test_account_for_both_errors_and_the_two_edges():
    for lost, expected in [(0, 15), (1, 25), (2, 45), (4, 84)]:
        result = assess(packet(max_missing=lost))
        assert number(result["plan"]["max_indistinguishable_peak_difference"]) == expected
    assert assess(packet(max_missing=0, resolution=15))["status"] == "plan_sufficient"
    assert assess(packet(max_missing=0, resolution=14))["status"] == "plan_insufficient"
    assert (
        assess(
            packet(
                max_missing=0,
                resolution=14,
                windows_ns=[[t, t] for t in range(0, 80000001, 20000000)],
            )
        )["status"]
        == "plan_sufficient"
    )
    assert assess(packet(max_change=0, resolution=3))["status"] == "plan_insufficient"
    assert assess(packet(max_change=0, resolution=4))["status"] == "plan_sufficient"


def test_recorder_requirements_and_a_fixed_alternative_with_one_loss():
    plan = assess(packet())["plan"]
    assert number(plan["max_distance_ns_for_resolution"]) == 12_000_000
    assert plan["max_reading_error_for_resolution"] is None
    assert assess(packet(reading_error=0))["status"] == "plan_insufficient"
    dense = [[0, 0]] + [[(i - 1) * 10**6, (i + 1) * 10**6] for i in range(10, 80, 10)]
    dense.append([80_000_000, 80_000_000])
    result = assess(packet(windows_ns=dense))
    assert result["status"] == "plan_sufficient"
    assert number(result["plan"]["worst_distance_ns"]) == 11_000_000
    assert number(result["plan"]["max_reading_error_for_resolution"]) == Q(5, 2)
    assert (
        assess(packet(max_change=0, resolution=3))["plan"]["max_distance_ns_for_resolution"] is None
    )
    constant = assess(packet(max_change=0, resolution=4))["plan"]
    assert number(constant["max_distance_ns_for_resolution"]) == 80_000_000
    assert number(constant["max_reading_error_for_resolution"]) == 2


def test_recorded_timing_can_resolve_a_hold_without_changing_plan():
    p = packet([18] * 5)
    loose = assess(p)
    assert loose["status"] == "unresolved" and number(loose["peak"]["maximum"]) == 31
    for row in p["capture"]["attempts"]:
        row["time_ns"] = [row["slot"] * 20000000] * 2
    tight = assess(p)
    assert tight["plan"] == loose["plan"]
    assert number(tight["peak"]["maximum"]) == 30
    assert tight["status"] == "within_declared_bounds"


def test_individual_neighbor_checks_can_disagree_on_the_middle_time():
    opts = dict(duration_ns=10, windows_ns=[[0, 0], [1, 9], [10, 10]], reading_error=0, per_ns=1)
    # Slot 1 has to be at least 6 from both edges. Each adjacent pair fits in isolation.
    for values in ([0, 6, None], [None, 6, 0]):
        assert assess(packet(values, **opts))["status"] == "within_declared_bounds"
    bad = assess(packet([0, 6, 0], **opts))
    assert bad["status"] == "invalid" and "slot 2" in bad["errors"][0]
    ok = assess(packet([0, 5, 0], **opts))
    assert number(ok["peak"]["sample_times_ns"]["1"]) == 5


def test_consistency_between_distant_readings_and_zero_rate():
    p = packet([0, 2, 4, 6, 8], max_change=0)
    assert assess(p)["status"] == "invalid"
    p = packet([0, 2, 4, 2, 2], max_change=0)
    result = assess(p)
    assert result["status"] == "within_declared_bounds"
    assert number(result["peak"]["minimum"]) == number(result["peak"]["maximum"]) == 2


def test_a_gap_cannot_hide_a_violation_or_grant_unplanned_support():
    assert assess(packet([None] * 5))["reason"] == "no_observations"
    small = assess(packet([0, None, 0, None, 0]))
    assert number(small["peak"]["maximum"]) <= 30 and small["status"] == "unresolved"
    assert small["reason"] == "missing_budget_exceeded"
    assert assess(packet([33, None, 33, None, 33]))["status"] == "violated"
    assert assess(packet([32, None, 32, None, 32]))["status"] == "unresolved"
    for status in ("occluded", "unmeasured", "sensor_invalid", "abstained", "out_of_distribution"):
        p = packet([None, 0, 0, 0, 0])
        p["capture"]["attempts"][0]["status"] = status
        assert assess(p)["unavailable"] == {"0": status}


def test_exact_boundary_beyond_binary64():
    p = packet(
        [1, 1],
        windows_ns=[[0, 0], [1, 1]],
        duration_ns=1,
        reading_error=0,
        tolerance=1,
        resolution=0,
        per_ns=10**18,
        max_missing=0,
    )
    result = assess(p)
    maximum = number(result["peak"]["maximum"])
    assert maximum == 1 + Q(1, 2 * 10**18) and float(maximum) == 1
    assert result["reason"] == "opposing_histories"


@pytest.mark.parametrize(
    "changed",
    [
        {"duration_ns": 0},
        {"max_change": True},
        {"max_change": -1},
        {"per_ns": 0},
        {"resolution": 31},
        {"reading_error": 1.0},
        {"max_missing": 5},
        {"max_missing": -1},
        {"windows_ns": []},
        {"windows_ns": [[0, 1], [1, 2]]},
        {"windows_ns": [[3, 4], [1, 2]]},
        {"windows_ns": [[0, 1], [2, 80000001]]},
        {"windows_ns": [[1, 0], [2, 3]]},
        {"windows_ns": [[0, 0]] * (MAX_SLOTS + 1)},
        {"clock_evidence_sha256": "??"},
        {"rate_evidence_sha256": None},
        {"unlimited": True},
    ],
)
def test_bad_plans(changed):
    with pytest.raises(ValueError):
        assess(packet(**changed))


@pytest.mark.parametrize(
    "field,value",
    [
        ("slot", True),
        ("slot", 0),
        ("value", False),
        ("value", -1),
        ("value", 1.2),
        ("time_ns", None),
        ("time_ns", [19000000, 21000001]),
        ("time_ns", [19000001, 19000000]),
        ("raw_sha256", None),
        ("raw_sha256", digest(2)),
        ("status", "occluded"),
    ],
)
def test_bad_readings(field, value):
    p = packet([0] * 5)
    p["capture"]["attempts"][1][field] = value
    with pytest.raises(ValueError):
        assess(p)


@pytest.mark.parametrize(
    "key,value",
    [
        ("hold_id", "other"),
        ("contract_sha256", digest("foreign")),
        ("configuration_sha256", digest(8)),
        ("measurement_identity", {}),
        ("origin", "unidentified"),
        ("attempts", []),
    ],
)
def test_wrong_assignment(key, value):
    p = packet([0] * 5)
    p["capture"][key] = value
    with pytest.raises(ValueError):
        assess(p)


def test_external_pins_and_report_replay():
    p = packet([0] * 5)
    raw = canonical_bytes(p)
    pins = dict(contract_sha256=CONTRACT, capture_sha256=digest(p))
    result = audit_hold(raw, **pins)
    for key in pins:
        with pytest.raises(ValueError, match="pin mismatch"):
            audit_hold(raw, **{**pins, key: digest("new")})
    for report in [
        dict(result, status="violated"),
        dict(result, physical_decision="accepted"),
        dict(result, observed=5.0),
        dict(result, peak=None),
    ]:
        with pytest.raises(ValueError, match="report"):
            verify_hold(raw, canonical_bytes(report), **pins)
    for bad in [b'{"x":1,"x":2}', b'{"y":1e-555}', b"[]", b"[" * 4000, b" " * 2097153]:
        with pytest.raises(ValueError):
            audit_hold(
                bad, contract_sha256=CONTRACT, capture_sha256=hashlib.sha256(bad).hexdigest()
            )


def test_biggest_packet_and_report_fit_reader():
    p = packet(
        [1] * MAX_SLOTS, windows_ns=[[i, i] for i in range(MAX_SLOTS)], duration_ns=MAX_SLOTS - 1
    )
    report = assess(p)
    assert report["status"] == "within_declared_bounds"
    assert (
        verify_hold(
            canonical_bytes(p),
            json.dumps(report, indent=2).encode(),
            contract_sha256=digest(p["contract"]),
            capture_sha256=digest(p),
        )
        == report
    )


def test_installed_cli_semantics(tmp_path, monkeypatch, capsys):
    path = tmp_path / "hold.json"
    dest = tmp_path / "result.json"

    def run(p, *options):
        path.write_bytes(canonical_bytes(p))
        monkeypatch.setattr(
            "sys.argv",
            [
                "instrumentation",
                str(path),
                "--kind",
                "hold",
                "--contract-sha256",
                digest(p["contract"]),
                "--capture-sha256",
                digest(p),
                *map(str, options),
            ],
        )
        with pytest.raises(SystemExit) as exc:
            main()
        out = capsys.readouterr()
        return exc.value.code, json.loads(out.out) if out.out else None

    assert run(packet(max_missing=0))[0] == 0
    assert run(packet())[0] == 1
    assert run(packet([0] * 5), "--out", dest)[0] == 0
    assert run(packet([0] * 5), "--verify-report", dest)[0] == 0
    assert run(packet([0] * 5), "--out", dest)[0] == 2
    assert run(packet([0] * 5), "--period-ns", 1)[0] == 2
    assert run(packet([0] * 5), "--out", path)[0] == 2
    code, out = run(packet([0, 0, 0, 0, 1]), "--verify-report", dest)
    assert code == 1 and out["status"] == "invalid"
