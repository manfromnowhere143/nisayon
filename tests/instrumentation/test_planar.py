"""Adversarial checks for one shared planar reference."""

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, permutations, product
from random import Random

import pytest

from examples.qualification.planar_reference import conventional
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.instrumentation import _disks, planar
from nisayon.instrumentation.__main__ import main


def packet(points, shared=6, tolerance=5, local=None):
    plan, observed = [], []
    for i, xy in enumerate(points):
        name = f"a{i}"
        plan.append({"trial_id": name, "local_radius": 0 if local is None else local[i]})
        observed.append(
            {
                "trial_id": name,
                "status": "observed" if xy else "missing",
                "raw_sha256": digest([i, xy]),
                "xy": list(xy) if xy else None,
            }
        )
    contract = {
        "measurement_identity": {
            "measurand": "planar residual",
            "frame": "fixture",
            "unit": "um",
            "method": "control",
            "calibration_sha256": "a" * 64,
        },
        "configuration_sha256": "b" * 64,
        "protocol_sha256": "c" * 64,
        "shared_radius": shared,
        "tolerance": tolerance,
        "planned_trials": plan,
    }
    return {
        "schema": "nisayon.instrumentation.planar_input.v1",
        "contract": contract,
        "capture": {
            "contract_sha256": digest(contract),
            "origin": "exposed_control",
            "attempts": observed,
        },
    }


def pins(block):
    return {"contract_sha256": digest(block["contract"]), "capture_sha256": digest(block)}


def audit(block):
    return planar.audit_planar(canonical_bytes(block), **pins(block))


TRIPLE = [(-5, -2), (5, -2), (0, 6)]


def test_three_irreducible_readings_and_an_exact_lower_bound(monkeypatch):
    for pair in combinations(TRIPLE, 2):
        assert audit(packet(pair))["status"] == "unresolved"
    for order in permutations(TRIPLE):
        block = packet(order)
        result = audit(block)
        assert result["reason"] == "no_common_translation"
        assert len(result["bounded"]["support"]) == 3
        assert result["bounded"]["minimum_power"] == {"numerator": 1521, "denominator": 256}
    monkeypatch.setattr(
        _disks, "minimum_power_support", lambda _: pytest.fail("searched during review")
    )
    assert (
        planar.verify_planar(canonical_bytes(block), canonical_bytes(result), **pins(block))
        == result
    )


def test_one_missing_trial_cannot_hide_a_conflict_or_supply_support():
    block = packet([(-6, 0), (6, 0), None])
    assert audit(block)["status"] == "violated"
    block = packet([(0, 0), (1, 0), None], shared=1)
    assert audit(block)["unavailable"] == {"a2": "missing"}
    block["capture"]["attempts"].pop()
    result = audit(block)
    assert result["unavailable"] == {"a2": "absent"} and result["status"] == "unresolved"
    block["capture"]["attempts"].clear()
    assert audit(block)["unrestricted"] is None
    assert audit(block)["status"] == "unresolved"


def test_equality_and_realizable_are_distinct():
    # Maximum over all translations and local errors is exactly seven.
    assert audit(packet([(3, 4)], 1, 7, [1]))["status"] == "within_declared_bounds"
    # Same vector, only the best-case error is within the limit.
    assert audit(packet([(3, 4)], 1, 3, [1]))["status"] == "unresolved"
    assert audit(packet([(3, 4)], 1, 2, [1]))["reason"] == "outside_reference_bound"
    assert audit(packet([(0, 0)], 0, 0))["status"] == "within_declared_bounds"
    assert audit(packet([(0, 0)], 0, 0, [1]))["status"] == "unresolved"
    # The origin is a real constraint even if every pair overlaps.
    t = packet([(-5, 8), (5, 8)], 5, 5)
    assert conventional.compare(t)["pairs"] == "unresolved"
    assert audit(t)["reason"] == "outside_reference_bound"
    assert audit(t)["unrestricted"]["feasible"]


def test_rounding_cannot_hide_a_strict_excess():
    h = 10**15
    assert float(h * h + 1) == float(h * h)
    assert audit(packet([(h, 1)], 0, h))["status"] == "violated"
    assert audit(packet([(-h, 1), (h, 0)], h, h))["reason"] == "no_common_translation"
    assert audit(packet([(-h, 0), (h, 0)], h, h))["status"] == "unresolved"


def test_all_small_triples_against_circle_intersections():
    # 1,140 triples, including coincident centers and point disks.
    family = [(*c, r) for c, r in product([(0, 0), (1, 0), (2, 0), (0, 2), (2, 2)], range(4))]
    for selected in combinations(family, 3):
        disks = [_disks.Disk(*d) for d in selected]
        cert = planar._certificate(disks, list(range(3)), None)
        assert cert["feasible"] == conventional.intersection(selected)[1]


def test_exact_small_heterogeneous_blocks_and_relaxation():
    generator = Random(149)
    for _ in range(220):
        n = generator.randrange(1, 11)
        points = [(generator.randint(-8, 8), generator.randint(-8, 8)) for _ in range(n)]
        radii = [generator.randrange(6) for _ in points]
        tolerance = generator.randrange(10)
        bound = generator.randrange(9)
        a = packet(points, bound, tolerance, radii)
        b = packet(points, bound + 1, tolerance, [u + 1 for u in radii])
        before, after = audit(a), audit(b)
        for v, answer in ((a, before), (b, after)):
            ordinary = conventional.compare(v)
            assert answer["status"] == ordinary["ordinary"]
            assert answer["unrestricted"]["feasible"] == ordinary["unrestricted"]
        assert after["status"] in (before["status"], "unresolved")


@pytest.mark.parametrize(
    "change", ["status", "scope", "weight", "false_min", "mix", "drop", "bad_support", "source"]
)
def test_do_not_trust_a_saved_report(change):
    block = packet(TRIPLE)
    report = audit(block)
    cert = report["bounded"]
    if change == "status":
        report["status"] = "within_declared_bounds"
    elif change == "scope":
        report["physical_decision"] = "accepted"
    elif change == "weight":
        cert["support"][0]["weight"]["numerator"] += 1
    elif change == "false_min":
        cert["support"] = [{"trial_id": "a0", "weight": {"numerator": 1, "denominator": 1}}]
    elif change == "mix":
        cert["support"][0]["trial_id"] = None
    elif change == "drop":
        del report["unrestricted"]
    elif change == "bad_support":
        cert["support"] = None
    else:
        report["raw_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        planar.verify_planar(canonical_bytes(block), canonical_bytes(report), **pins(block))


@pytest.mark.parametrize(
    "field",
    [
        "tolerance",
        "shared_radius",
        "configuration_sha256",
        "measurement_identity",
        "planned_trials",
    ],
)
def test_plan_substitutions_even_with_updated_packet_hash(field):
    a = packet(TRIPLE)
    changed = deepcopy(a)
    contract = changed["contract"]
    if field == "measurement_identity":
        contract[field]["unit"] = "px"
    elif field == "planned_trials":
        contract[field][0]["local_radius"] = 2
    elif field == "configuration_sha256":
        contract[field] = "d" * 64
    else:
        contract[field] += 1
    with pytest.raises(ValueError, match="contract pin"):
        audit(changed)
    changed["capture"]["contract_sha256"] = digest(contract)
    with pytest.raises(ValueError, match="contract pin"):
        planar.audit_planar(
            canonical_bytes(changed),
            capture_sha256=digest(changed),
            contract_sha256=digest(a["contract"]),
        )


@pytest.mark.parametrize(
    "change",
    [
        "alias",
        "missing",
        "extra",
        "unknown",
        "duplicate",
        "negative",
        "boolean",
        "huge",
        "float",
        "source",
        "id",
        "empty",
        "omitted",
    ],
)
def test_invalid_evidence(change):
    a = packet(TRIPLE)
    rows = a["capture"]["attempts"]
    plan = a["contract"]["planned_trials"]
    if change == "alias":
        rows[1]["raw_sha256"] = rows[0]["raw_sha256"]
    elif change == "missing":
        rows[0]["status"] = "occluded"
    elif change == "extra":
        rows[0]["verdict"] = "supported"
    elif change == "unknown":
        rows[0]["trial_id"] = "other"
    elif change == "duplicate":
        plan[0]["trial_id"] = plan[1]["trial_id"]
    elif change == "negative":
        plan[0]["local_radius"] = -1
    elif change == "boolean":
        rows[0]["xy"][0] = True
    elif change == "huge":
        rows[0]["xy"][0] = 10**15 + 1
    elif change == "float":
        a["contract"]["shared_radius"] = 0.0
    elif change == "source":
        rows[1]["raw_sha256"] = "no"
    elif change == "id":
        rows[0]["trial_id"] = None
    elif change == "empty":
        plan.clear()
    else:
        del a["contract"]["measurement_identity"]["method"]
    a["capture"]["contract_sha256"] = digest(a["contract"])
    with pytest.raises(ValueError):
        audit(a)


def test_wrong_byte_pin_and_duplicate_keys():
    block = packet(TRIPLE)
    raw = canonical_bytes(block)
    with pytest.raises(ValueError, match="capture pin"):
        planar.audit_planar(raw + b" ", **pins(block))
    raw = b'{"schema":"spoof",' + raw[1:]
    with pytest.raises(ValueError, match="Duplicate JSON"):
        planar.audit_planar(
            raw,
            contract_sha256=pins(block)["contract_sha256"],
            capture_sha256=sha256(raw).hexdigest(),
        )


def test_cli_outcomes_and_receipt(monkeypatch, tmp_path, capsys):
    capture, report = tmp_path / "reading.json", tmp_path / "out.json"

    def run(block, *extra):
        capture.write_bytes(canonical_bytes(block))
        monkeypatch.setattr(
            "sys.argv",
            [
                "instrumentation",
                str(capture),
                "--kind",
                "planar",
                "--contract-sha256",
                pins(block)["contract_sha256"],
                "--capture-sha256",
                pins(block)["capture_sha256"],
                *map(str, extra),
            ],
        )
        with pytest.raises(SystemExit) as e:
            main()
        return e.value.code, capsys.readouterr().out

    ok = packet([(0, 0)], 1)
    code, value = run(ok, "--out", report)
    assert code == 0 and decode_json(value)["physical_decision"] == "unresolved"
    assert run(ok, "--verify-report", report)[0] == 0
    assert run(ok, "--out", report)[0] == 2
    assert run(ok, "--period-ns", 2)[0] == 2
    bad = packet(TRIPLE)
    assert decode_json(run(bad, "--verify-report", report)[1])["status"] == "invalid"
    assert decode_json(run(bad)[1])["status"] == "violated"
    assert decode_json(run(packet([None]))[1])["status"] == "unresolved"


def test_positive_and_negative_equal_power_centers():
    # Unequal radii move the minimizer away from the midpoint.
    r = audit(packet([(0, 0), (4, 0)], 5, 0, [1, 3]))
    q = r["unrestricted"]["center"][0]
    assert Fraction(q["numerator"], q["denominator"]) == 1
    assert r["unrestricted"]["minimum_power"]["numerator"] == 0


def test_retained_three_corner_conflict_and_measured_boundary():
    from examples.qualification.planar_reference.sensitivity import thresholds
    from examples.qualification.planar_reference.study import RESULTS

    raw = (RESULTS / "left12.json").read_bytes()
    saved = (RESULTS / "proof.json").read_bytes()
    case = decode_json(raw)
    verified = planar.verify_planar(
        raw,
        saved,
        contract_sha256="a81727a5c72c4be972acf91e23537cdc89d7089e6b80eae9ce7076270a46c62b",
        capture_sha256="0aa892948456674ea15bf7108b7ba3118e21d0b553e4c55b609cb60a530f9676",
    )
    assert verified == audit(case)
    assert verified["reason"] == "no_common_translation"
    assert conventional.compare(case)["pairs"] == "unresolved"
    assert verified["observed"] == verified["planned"] == 54
    assert thresholds(case, verified) == {
        "pair": 513244,
        "joint": 555559,
        "all_realizations": 1178613,
        "gap": 42315,
        "active": ["left12_44", "left12_13", "left12_20"],
    }
    for u, expected in [(15559, "violated"), (15560, "unresolved")]:
        challenge = deepcopy(case)
        for row in challenge["contract"]["planned_trials"]:
            row["local_radius"] = u
        challenge["capture"]["contract_sha256"] = digest(challenge["contract"])
        assert audit(challenge)["status"] == expected


def test_unobserved_rows_preserve_all_statuses():
    case = packet([None] * len(planar.UNAVAILABLE))
    rows = case["capture"]["attempts"]
    for row, status in zip(rows, planar.UNAVAILABLE, strict=True):
        row["status"] = status
    assert audit(case)["unavailable"] == {r["trial_id"]: r["status"] for r in rows}


def test_block_order_and_resource_limits():
    points = [(i, 0) for i in range(planar.MAX_TRIALS)]
    block = packet(points, 0, planar.MAX_TRIALS)
    result = audit(block)
    assert result["status"] == "within_declared_bounds"
    block["capture"]["attempts"].reverse()
    assert audit(block)["bounded"] == result["bounded"]
    with pytest.raises(ValueError, match="512 planned"):
        audit(packet([*points, (0, 0)]))


def test_single_omissions_do_not_turn_missing_readings_into_support():
    from examples.qualification.planar_reference.contamination import examine
    from examples.qualification.planar_reference.study import RESULTS

    review = examine()
    assert review == decode_json((RESULTS / "contamination.json").read_bytes())
    # Three fitted models reuse the same two individual source locations.
    exceptions = [
        case["single_omission"]["permits_fit"]
        for case in review["blocks"]["image"].values()
        if case["single_omission"] and case["single_omission"]["permits_fit"]
    ]
    assert sorted(exceptions) == [["left12_44"]] * 3 + [["left14_36"]] * 3
    assert review["summary"]["fold"]["still_impossible"] == 9
    assert review["illustration"]["single_omission"]["permits_fit"] == [
        "left12_13",
        "left12_20",
        "left12_44",
    ]
