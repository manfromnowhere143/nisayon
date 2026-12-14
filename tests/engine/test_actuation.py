"""Challenge each evidence boundary, including a changed archive with valid checksums."""

import gzip
from itertools import combinations, product

import pytest

from examples.qualification.g1_latch import audit, measurement, plan, review
from nisayon.engine.actuation import loss_moments, review_actuation
from nisayon.engine.io import canonical_bytes, decode_json
from nisayon.qualification.bundle import _pack, _read_bundle, _sha

A = (1, 2, 5, 6, 7)
B = (1, 3, 4, 5, 8)
MOMENTS = (5, 21, 115)
LABELS = {A: "rejected", B: "supported"}


def test_knowledge_of_outcomes_required_for_consensus():
    samples = [False] + [None] * 8 + [False]
    one = review_actuation(samples, moments=MOMENTS, outcomes={B: "supported"})
    assert set(one.possible) == {A, B} and one.missing == (A,)
    assert one.outcome == "unresolved"
    for label, expected in [
        ("supported", "supported"),
        ("rejected", "unresolved"),
        ("unresolved", "unresolved"),
    ]:
        assert (
            review_actuation(samples, moments=MOMENTS, outcomes={A: label, B: "supported"}).outcome
            == expected
        )
    assert (
        review_actuation(
            samples, moments=MOMENTS, outcomes=dict.fromkeys((A, B), "rejected")
        ).outcome
        == "rejected"
    )
    assert len(review_actuation(samples).possible) == 256
    assert len(review_actuation(samples, moments=(5, None, None)).possible) == 56


def test_one_inverted_reading_can_turn_the_fall_into_apparent_support():
    readings = [None] * 10
    readings[2] = False
    assert review_actuation(readings, moments=MOMENTS, outcomes=LABELS).outcome == "supported"

    def guarded():
        return review_actuation(readings, moments=MOMENTS, outcomes=LABELS, max_sample_errors=1)

    assert guarded().outcome == "unresolved"
    readings[3] = False
    assert guarded().outcome == "unresolved"
    readings[6] = True
    assert guarded().possible == (A,) and guarded().outcome == "rejected"


def test_exact_logger_budget_checks_all_masks_and_all_smaller_schedules():
    for powered, counts, costs in [
        (True, (256, 247, 9, 251, 247), (1, 2, 3)),
        (False, (1024, 908, 128, 969, 940), (2, 3, 5)),
    ]:
        r = measurement.comparison(ends_powered=powered)
        assert (
            tuple(
                r[k]
                for k in (
                    "histories",
                    "moment_classes",
                    "alias_pairs",
                    "classes_with_outage_count",
                    "classes_with_longest_outage",
                )
            )
            == counts
        )
        slots = range(1, 9) if powered else range(10)
        groups = {}
        for bits in product((False, True), repeat=len(slots)):
            lost = tuple(i for i, x in zip(slots, bits, strict=True) if x)
            groups.setdefault(loss_moments(lost), []).append(lost)
        aliases = [pair for group in groups.values() for pair in combinations(group, 2)]
        for dist, (key, n) in enumerate(
            zip(("exact", "one_erasure", "one_inversion"), costs, strict=True), 1
        ):
            # Independent distance oracle, including collisions between three histories.
            def valid(indices, dist=dist, aliases=aliases):
                return all(sum((j in a) != (j in b) for j in indices) >= dist for a, b in aliases)

            assert not any(valid(p) for p in combinations(slots, n - 1))
            assert [p for p in combinations(slots, n) if valid(p)] == r[key]["choices"]
            assert r[key]["count"] == n


@pytest.mark.parametrize(
    "samples, options",
    [
        ([], {}),
        ([False] * 11, {}),
        ([1], {}),
        ([0.0], {}),
        ([False], {"moments": (1, 0, 0)}),
        ([None], {"moments": (True, 0, 0)}),
        ([None], {"moments": (0, -1, None)}),
        ([None], {"outcomes": {(0,): "success"}}),
        ([None], {"outcomes": {(False,): "supported"}}),
        ([None], {"outcomes": {(1,): "supported"}}),
        ([None], {"max_sample_errors": 1}),
        ([True], {"max_sample_errors": True}),
        ([True], {"max_sample_errors": -1}),
    ],
)
def test_refuse_malformed_or_contradictory_samples(samples, options):
    with pytest.raises(ValueError):
        review_actuation(samples, **options)


def test_all_physical_records_and_the_two_neighbors():
    def read(case):
        return review.read(review.FOLDER / (case + ".nisayon.zip"), review.PINS[case])

    recovery, retry, near = map(read, ("recovery", "retry", "neighbors"))
    assert [review.summary(item)["steps"] for item in (recovery, retry, near)] == [
        152000,
        144890,
        88890,
    ]
    assert {p["consensus"] for p in recovery["pairs"]} == {"supported"}
    assert [p["indices"] for p in retry["pairs"] if p["consensus"] == "unresolved"] == [
        [15, 16],
        [17, 18],
    ]
    assert [p["minimum_samples_for_labels"] for p in retry["pairs"]] == [0] * 7 + [1, 1]
    assert retry["single_step_for_all_masks"] == [2, 3, 6, 7]
    assert all(
        not p["same_next_state"] for frame in (recovery, retry, near) for p in frame["pairs"]
    )
    assert [t["task"]["violations"].get("fall") for t in near["trials"]] == [
        454,
        None,
        435,
        None,
    ] + [None] * 8
    assert review.summary(near)["tasks"] == {"rejected": 2, "supported": 10}
    differences = review.repeat_differences(retry, near)
    assert differences["physical_or_decision"] == {}
    assert set(differences["retry_clocks_ns"]) == {"15", "16", "17", "18"}
    near["trials"][0]["retries"][0]["issued"] = False
    assert review.repeat_differences(retry, near)["physical_or_decision"] == {
        "15": ["retry_decisions"]
    }


@pytest.mark.parametrize(
    "fault, message",
    [
        ("window", "different substep observations"),
        ("drive", "unmodeled actuation"),
        ("offset", "different joint map"),
        ("missing", "incomplete integration"),
        ("order", "changed enrollment"),
        ("verdict", "saved assessment contradicts records"),
    ],
)
def test_rehashed_evidence_fails_semantic_review(tmp_path, fault, message):
    base = review.FOLDER / "neighbors.nisayon.zip"
    index, files, pin = _read_bundle(base, schema=plan.SCHEMA)
    assert pin == review.PINS["neighbors"]
    name = "evidence/00.result.json.gz"
    data = decode_json(gzip.decompress(files[name]))
    if fault == "window":
        data["window"][1][2] = 0
    elif fault == "drive":
        # A nonzero, partial actuator effect violates the binary model.
        next(force for i, force in data["runs"] if i == 3331)[4] = 0.125
    elif fault == "offset":
        data["dofs"][0] = 0
    elif fault == "missing":
        data["count"] -= 1
    elif fault == "order":
        spec = decode_json(files["evidence/plan.json"])
        spec["assignments"].reverse()
        files["evidence/plan.json"] = canonical_bytes(spec)
    else:
        report = decode_json(files["assessment.json"])
        report["trials"][0]["task"]["outcome"] = "supported"
        files["assessment.json"] = canonical_bytes(report)
    files[name] = gzip.compress(canonical_bytes(data), mtime=0)
    index["files"] = {k: {"bytes": len(v), "sha256": _sha(v)} for k, v in files.items()}
    packed = _pack({"bundle.json": canonical_bytes(index), **files})
    path = tmp_path / "altered.nisayon.zip"
    path.write_bytes(packed)
    try:
        with pytest.raises(ValueError, match=message):
            review.read(path, _sha(packed))
    finally:
        path.unlink()


def test_external_identity_and_incomplete_frame():
    path = review.FOLDER / "neighbors.nisayon.zip"
    with pytest.raises(ValueError, match="wrong external checkpoint"):
        review.read(path, review.PINS["retry"])
    _, files, _ = _read_bundle(path, schema=plan.SCHEMA)
    files.pop("evidence/00.result.json.gz")
    with pytest.raises(KeyError, match="00.result"):
        review.derive(files)


def test_local_resolution_changes_only_one_of_the_pair_decisions():
    report = review.read(review.FOLDER / "resolution.nisayon.zip", review.PINS["resolution"])
    summary = review.summary(report)
    assert summary["steps"] == 73720
    assert [p["trials"] for p in summary["different_outcomes"]] == [[1, 2], [6, 7]]
    assert [p["step_ns"] for p in summary["different_outcomes"]] == [1000000, 500000]
    assert [summary["violations_by_trial"][k]["fall"] for k in ("1", "6")] == [479, 473]
    assert [report["trials"][i]["task"]["outcome"] for i in [0, 3, 4, 5, 8, 9]] == ["supported"] * 6


@pytest.mark.parametrize("column", [0, 1, 2, 3, 4])
def test_even_the_first_half_of_a_single_loss_slot_has_to_be_observed(column):
    _, files, _ = _read_bundle(review.FOLDER / "resolution.nisayon.zip", schema=plan.SCHEMA)
    start = decode_json(files["evidence/01.start.json"])
    record = decode_json(gzip.decompress(files["evidence/01.result.json.gz"]))
    # Mutate a half-step while preserving all ten coarse observations.
    if column < 3:
        record["fine"][2][column] += 1
    else:
        record["fine"][2][column][0] += 0.01
    with pytest.raises(ValueError, match="incorrect fine integration"):
        audit._check_resolution(start, record, {"steps": record["count"]})
