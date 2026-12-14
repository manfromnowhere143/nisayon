"""Verify both sides of the copied-coordinate limit and challenge its sources."""

import math
import sys
from fractions import Fraction

import pytest

from examples.qualification.lift_threshold import decision, observation, review_transfer
from nisayon.engine.io import canonical_bytes, decode_json, file_digest
from nisayon.qualification.bundle import _read_bundle

ROOT = review_transfer.RESULT
BUNDLE = ROOT / "observation.nisayon.zip"
PIN = "cd8ad0d072a398195e8f611555d0db11fb81119feb271c85b80ae4921bf2512e"
R = Fraction(12526887, 268435456)
MID = Fraction(42922881, 268435456)
SETTING = 0.023789018392562866


@pytest.fixture(scope="module")
def current():
    return decision.direct(BUNDLE, PIN)


def direct_rows():
    _, data, _ = _read_bundle(BUNDLE, schema=decision.SCHEMA, identity_field="protocol_sha256")
    return [decode_json(data[f"evidence/confirm/{i}.json"]) for i in range(71)]


def test_both_computations_and_all_charges(current):
    assert file_digest(ROOT / "OBSERVATION.md") == observation.PLAN
    full = observation.review(BUNDLE, PIN, ROOT)
    assert full["context"] != full["planning_context"]
    assert full["direct"] == current.boundary()
    assert len(full["cover"]["chosen"]) == 35
    assert full["direct"]["status"] == "no_common_setting"
    assert Fraction(full["radius"]) == R
    assert len(full["smaller_blocks"]) == 4
    assert {r["threshold"] for r in full["smaller_blocks"]} == {SETTING}
    assert {p: m["calls"] for p, m in full["cost"]["phases"].items()} == {
        "discover": 7,
        "edges": 7,
        "confirm": 71,
    }
    assert sum(r["calls"] for r in full["cost"]["by_method"].values()) == 4284
    assert full["deployment_decision"] == "unresolved"


def test_fixed_two_choice_rule_attains_strict_lower_bound_without_reset_identity(current):
    # Exact construction for every e<R. Each feasible reading is within
    # the open radius-R interval around its true coordinate.
    x = current.x[current.pivot]
    assert x - R == MID
    for s, v in current.x.items():
        if abs(x - v) < 2 * R:
            assert SETTING in current.good[s]
        if s != current.pivot:
            assert 0 in current.good[s]
    assert current.x[220031] + R == MID
    assert current.decide(MID, Fraction(math.nextafter(float(R), 0)))["status"] == "witness"
    collision = current.decide(MID, R)
    assert collision["status"] == "no_common_setting"
    assert collision["possible"] == [220011, 220017, 220019, 220026, 220031]
    assert current.decide(MID, 2 * R)["status"] == "no_common_setting"
    # Decimal strings denote exact decimal inputs. Rounding the endpoints
    # for display can remove both extreme resets from a closed interval.
    rounded = current.decide(Fraction("0.15990019217133522"), Fraction("0.04666629061102867"))
    assert rounded["possible"] == [220011, 220017, 220019]
    assert rounded["threshold"] == 0.0


def test_decision_depends_on_evidence_not_just_block_size(current):
    assert current.decide(Fraction(1, 5), Fraction(1, 25))["threshold"] == SETTING
    assert current.decide(Fraction(1), Fraction(0))["status"] == "incompatible_reading"
    assert current.decide(Fraction(1, 2), Fraction(1, 10))["threshold"] == 0
    # The first uncovered upper-side block contains a reset absent from
    # the direct trial at the repair setting. Silence proves no impossibility.
    lo, hi = current.x[220026], current.x[220000]
    assert current.decide((hi + lo) / 2, (hi - lo) / 2)["status"] == "unresolved"
    with pytest.raises(ValueError):
        current.decide(MID, -R)
    with pytest.raises(ValueError):
        current.decide(float(MID), R)


def test_loss_of_either_half_of_the_proof():
    rows = direct_rows()
    for skip in (32, 33, 34, 35, 38, 70):
        panel = decision.Panel([r for i, r in enumerate(rows) if i != skip])
        assert panel.boundary()["status"] == "unresolved"
    with pytest.raises(ValueError, match="missing panel"):
        decision.Panel(rows[1:])


def test_current_reader_refuses_mixed_installations_and_changed_resets():
    for field in ("context", "reset"):
        rows = direct_rows()
        rows[-1][field] = "f" * 64
        with pytest.raises(ValueError):
            decision.Panel(rows)
    with pytest.raises(ValueError, match="wrong observation"):
        decision.direct(BUNDLE, "0" * 64)


def test_lost_upper_endpoint_is_not_confirmation():
    _, data, _ = _read_bundle(BUNDLE, schema=decision.SCHEMA, identity_field="protocol_sha256")
    data.pop("assessment.json")
    path = "evidence/edges/0.json"
    trial = decode_json(data[path])
    trial["threshold"] = math.nextafter(trial["threshold"], 0)
    data[path] = canonical_bytes(trial)
    with pytest.raises(ValueError, match="wrong trial identity"):
        observation.assess(data, ROOT)


@pytest.mark.parametrize(
    "extra",
    [
        ["--reading", "1/0", "--error", "0"],
        ["--reading", "0.3"],
        ["--reading", "0.2", "--error", "-1"],
        [],
    ],
)
def test_invalid_cli_has_no_verdict(monkeypatch, capsys, extra):
    monkeypatch.setattr(
        sys, "argv", ["decision", str(BUNDLE), "--sha256", PIN if extra else "0" * 64, *extra]
    )
    with pytest.raises(SystemExit) as error:
        decision.main()
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert not captured.out and "error" in captured.err and "Traceback" not in captured.err
