"""Bound the claims of the applied-drive example, including sharp time faces."""

from copy import deepcopy
from fractions import Fraction
from pathlib import Path

import pytest

from examples.qualification.g1_observation import balance, compare, extract, plan
from nisayon.engine.actuation import review_actuation
from nisayon.engine.drive_observation import alignments
from nisayon.engine.io import canonical_bytes, decode_json
from nisayon.instrumentation import drive
from nisayon.qualification.bundle import _pack, _read_bundle, _sha


@pytest.fixture
def development():
    fixture = decode_json(Path(drive.__file__).with_name("drive_example.json").read_bytes())
    return fixture["contract"], fixture["captures"]


def histories(result):
    return {tuple(row["lost"]) for row in result["compatible"]}


def test_witness_and_minimum_measurement(development):
    spec, records = development
    a, b = plan.PATTERNS.values()
    report = extract.assess(spec, records["ambiguous"])
    assert report["reasons"] == ["opposed_outcomes"]
    assert report["witness"] == {"supported": list(b), "rejected": list(a)}
    assert histories(report) == {a, b}
    assert report["additional_exact_slots"] == [2]
    assert extract.assess(spec, records["complete"])["outcome"] == "supported"
    assert extract.assess(spec, records["fall"])["outcome"] == "rejected"
    for value, label in [(0, "rejected"), (spec["reference_uNm"], "supported")]:
        records["ambiguous"]["samples"][1]["effort_uNm"] = value
        assert extract.assess(spec, records["ambiguous"])["outcome"] == label


def test_harmless_ambiguity_and_missing_applicability(development):
    spec, records = development
    row = records["ambiguous"]
    h = spec["labels"]["rows"][1]["lost"]
    for key, value in zip(drive.MOMENTS, (len(h), sum(h), sum(k * k for k in h)), strict=True):
        row["moments"][key]["value"] = value
    result = extract.assess(spec, row)
    assert len(histories(result)) == 2
    assert result["outcome"] == "supported" and result["additional_exact_slots"] is None
    spec["labels"]["rows"][1]["outcome"] = "unresolved"
    result = extract.assess(spec, row)
    assert result["reasons"] == ["unresolved_labels"] and result["witness"] is None
    spec["labels"]["rows"].pop(1)
    result = extract.assess(spec, row)
    assert result["reasons"] == ["missing_labels"] and result["witness"] is None
    row["moments"].clear()
    result = extract.assess(spec, row)
    assert len(histories(result)) == 256 and result["additional_exact_slots"] is None
    assert result["assumptions"]["moments"] == [None] * 3
    assert extract.assess(dict(spec, powered_ends=False), row)["outcome"] == "unresolved"


def test_missing_single_summary_and_contradictions(development):
    spec, records = development
    row = records["invalid"]
    assert extract.assess(spec, row)["outcome"] == "invalid"
    row["moments"]["count"]["value"] = 9
    for n in [0, 1, 8]:
        result = extract.assess(dict(spec, max_inversions=n), row)
        assert result["outcome"] == "invalid" and histories(result) == set()
    row = records["ambiguous"]
    del row["moments"]["index_square_sum"]
    result = extract.assess(spec, row)
    assert len(histories(result)) > 2
    assert result["outcome"] == "unresolved" and "missing_labels" in result["reasons"]
    with pytest.raises(ValueError, match="undeclared"):
        extract.assess(dict(spec, aggregates="none"), row)


@pytest.mark.parametrize(
    ("width", "rate", "jitter", "count"),
    [
        (0, 100000, 0, 1),
        (999999, 100000, 0, 1),
        (1000000, 100000, 0, 2),
        (1000001, 100000, 0, 31),
        (2000000, 100000, 0, 31),
        (2000000, 0, 0, 3),
        (999999, 100000, 1, 256),
        (0, 0, 999999, 1),
    ],
)
def test_shared_clock_exact_arrangement(width, rate, jitter, count):
    fit = drive._clock(extract.markers(width, rate))
    cells = alignments(
        fit, extract.TIMES, start_ns=plan.ORIGIN, step_ns=plan.STEP, slots=10, jitter_ns=jitter
    )
    assert len(cells) == count
    assert {w.indices for w in cells} == compare.arrangements(width, rate, jitter)
    for w in cells:
        for t in [0, 20_000_000]:
            assert abs((w.slope - 1) * t + w.offset - width) <= width
        for k, stamp in zip(w.indices, extract.TIMES, strict=True):
            center = w.slope * (stamp - fit.source_origin_ns) + w.offset - width
            assert center + w.slope * jitter >= k * plan.STEP
            assert center - w.slope * jitter < (k + 1) * plan.STEP


def test_exact_common_clock_falsifies_marginal_assignment(development):
    spec, rows = development
    spec["clock"] = extract.markers(1000000)
    # Losses at 2 and 5 can be explained under an exact clock
    # for A. B would need a shift to 3 for the first sample and no shift
    # to 6 for the next. At equality a shift anywhere shifts every sample.
    row = rows["fall"]
    row["samples"][4]["effort_uNm"] = 0
    result = extract.assess(spec, row)
    assert histories(result) == {plan.PATTERNS["A"]}
    assert all(Fraction(w["rate"]) == 1 for w in result["alignments"])
    row["samples"][4]["effort_uNm"] = None
    assert histories(extract.assess(spec, row)) == set(plan.PATTERNS.values())
    assert extract.assess(dict(spec, clock=extract.markers(999999)), row)["outcome"] == "rejected"


def test_alignment_domain_never_truncated(development):
    spec, rows = development
    for clock in [extract.markers(3000000), dict(extract.markers(0), jitter_ns=1000000)]:
        with pytest.raises(ValueError):
            extract.assess(dict(spec, clock=clock), rows["complete"])
    spec["clock"]["markers"][1]["source_ns"] = plan.ORIGIN + plan.STEP
    with pytest.raises(ValueError):
        extract.assess(spec, rows["complete"])


def test_relaxation_only_adds_worlds_and_exact_case_reduces(development):
    spec, rows = development
    labels = {tuple(row["lost"]): row["outcome"] for row in spec["labels"]["rows"]}
    for name in ("fall", "complete", "ambiguous"):
        row = rows[name]
        for errors in (0, 1):
            samples = [
                None if s["effort_uNm"] is None else s["effort_uNm"] == 0 for s in row["samples"]
            ]
            previous = set()
            for width in (0, 999999, 1000000, 1000001):
                contract = dict(spec, clock=extract.markers(width), max_inversions=errors)
                result = extract.assess(contract, row)
                if width == errors == 0:
                    old = review_actuation(
                        [False, *samples, False],
                        moments=tuple(
                            row["moments"].get(k, {}).get("value") for k in drive.MOMENTS
                        ),
                        outcomes=labels,
                    )
                    assert (
                        histories(result) == set(old.possible) and result["outcome"] == old.outcome
                    )
                if errors:
                    exact = extract.assess(dict(contract, max_inversions=0), row)
                    assert histories(exact) <= histories(result)
                assert previous <= histories(result)
                previous = histories(result)


def test_unsupported_data_do_not_decide(development):
    spec, rows = development
    assert extract.assess(spec, rows["partial"])["reasons"] == [
        "unsupported_partial_or_out_of_band"
    ]
    for change, reason in [
        ({"clock": None}, "unbounded_timing"),
        ({"between_samples": "unknown"}, "unsupported_between_samples"),
    ]:
        report = extract.assess(dict(spec, **change), rows["complete"])
        assert report["reasons"] == [reason] and report["compatible"] is None
    for reason in ("unavailable", "shared_failure"):
        result = extract.assess(spec, dict(rows["fall"], availability=reason))
        assert result["outcome"] == "unresolved" and result["witness"] is None
    for change in (
        dict(channel="command"),
        dict(timestamp="receipt"),
        dict(unit="Nm"),
        dict(clock_id="another"),
    ):
        with pytest.raises(ValueError):
            extract.assess(spec, dict(rows["complete"], **change))


def test_context_and_label_structure(development):
    spec, rows = development
    row = rows["complete"]
    for change in (
        dict(step_ns=1000000),
        dict(start_ns=0),
        dict(reference_uNm=1234),
        dict(context=dict(spec["context"], motor=6)),
    ):
        with pytest.raises(ValueError, match="context"):
            extract.assess(dict(spec, **change), row)
    spec["labels"]["context_sha256"] = "0" * 64
    report = extract.assess(spec, row)
    assert report["outcome"] == "unresolved" and report["reasons"] == [
        "missing_labels",
        "wrong_label_context",
    ]
    assert report["witness"] is None
    for change in (
        {"lost": [1, 1]},
        {"lost": [True]},
        {"outcome": "pass"},
        {"evidence_sha256": "unknown"},
    ):
        altered = deepcopy(spec)
        altered["labels"]["rows"][0].update(change)
        with pytest.raises(ValueError):
            extract.assess(altered, row)
    spec["labels"]["rows"].append(spec["labels"]["rows"][0])
    with pytest.raises(ValueError):
        extract.assess(spec, row)


def test_rehashed_false_decision_and_external_pins(tmp_path):
    folder = tmp_path / "prepared"
    pins = drive.example(folder)
    a = (folder / "contract.json").read_bytes()
    b = (folder / "fall.json").read_bytes()
    args = dict(contract_sha256=pins["contract"], capture_sha256=pins["fall"])
    with pytest.raises(ValueError, match="capture pin"):
        drive.assess(a, b + b" ", **args)
    with pytest.raises(ValueError, match="contract pin"):
        drive.assess(a + b" ", b, **args)
    archive = tmp_path / "decision.nisayon.zip"
    sha = drive.export(archive, a, b, **args)
    assert drive.review_packet(archive, sha) == drive.assess(a, b, **args)
    with pytest.raises(FileExistsError):
        drive.export(archive, a, b, **args)
    with pytest.raises(ValueError, match="archive pin"):
        drive.review_packet(archive, "0" * 64)
    index, files, _ = _read_bundle(archive, schema=drive.SCHEMA, identity_field="contract_sha256")
    report = decode_json(files["assessment.json"])
    files["assessment.json"] = canonical_bytes(dict(report, outcome="supported"))
    forged = files["assessment.json"]
    index["files"]["assessment.json"] = {"sha256": _sha(forged), "bytes": len(forged)}
    archive.write_bytes(_pack({"bundle.json": canonical_bytes(index), **files}))
    with pytest.raises(ValueError, match="recomputation"):
        drive.review_packet(archive, _sha(archive.read_bytes()))


def test_retained_signals_and_demo_are_reconstructible(development):
    original = balance.read(balance.FOLDER / "balance.nisayon.zip", balance.PIN)
    spec, rows = extract.source()
    assert extract.demo(spec, rows, original) == {
        "contract": development[0],
        "captures": development[1],
    }
    assert len(original["trials"]) == 11
    assert sum(t["steps"] for t in original["trials"]) == 84540
    assert all(
        t["signals"]["balance_uNm"] == t["signals"]["direct_uNm"] for t in original["trials"]
    )
    assert [i for i, t in enumerate(original["trials"]) if t["task"]["outcome"] == "rejected"] == [
        9
    ]
    assert len(compare.supplementary(spec, rows, original)) == 2


def test_balance_refuses_a_shared_missing_term():
    record = {
        "mass_row": [1.0] * 42,
        "acceleration": [1.0] * 42,
        "external_max": 0.0,
        "bias": 1.0,
        "passive": 3.0,
        "constraint": 4.0,
        "time_ns": 0,
    }
    assert balance.reconstruct(record) == 36
    for change in (dict(external_max=0.01), dict(mass_row=[1.0] * 41), dict(bias=float("nan"))):
        with pytest.raises(ValueError):
            balance.reconstruct(dict(record, **change))


def test_schedule_respects_the_same_channel_and_joint_clock(development):
    spec, rows = development
    row = rows["ambiguous"]
    exact = extract.assess(spec, row)
    assert exact["same_clock"]["additional_sample_ns"] == [plan.ORIGIN + 5_000_000]
    edge = dict(spec, clock=extract.markers(1_000_000))
    same_clock = extract.assess(edge, row)["same_clock"]
    assert same_clock["additional_sample_ns"] == [plan.ORIGIN + 7_000_000]
    assert compare.schedule(spec, row, 1_000_000)["all_single_sample_solutions_ns"] == [
        plan.ORIGIN + 7_000_000,
        plan.ORIGIN + 13_000_000,
    ]
    wide = dict(spec, clock=extract.markers(1_000_001))
    answer = extract.assess(wide, row)
    record = answer["same_clock"]
    assert record["status"] == "indistinguishable" and answer["additional_exact_slots"] == [2]
    assert record["additional_sample_ns"] is None
    # Re-submit the collision using ordinary input magnitudes, with no missing samples.
    bits = record["common_loss_readings"]
    assert bits == [True, False, False, True, True, True, False, False]
    for sample, loss in zip(row["samples"], bits, strict=True):
        sample["effort_uNm"] = 0 if loss else spec["reference_uNm"]
    after = extract.assess(wide, row)
    assert histories(after) == set(plan.PATTERNS.values()) and after["reasons"] == [
        "opposed_outcomes"
    ]
    compare.matches(after, compare.conventional(wide, row, compare.arrangements(1_000_001, 100000)))


def test_inversion_is_spent_once_across_existing_and_proposed_readings(development):
    spec, rows = development
    noisy = dict(spec, max_inversions=1)
    # Three differing bits tolerate one inversion. Seeing one already
    # leaves a need for two, even if one world used the error allowance.
    proposal = extract.assess(noisy, rows["ambiguous"])["same_clock"]
    assert proposal["additional_sample_ns"] == list(extract.TIMES[1:4])
    row = rows["fall"]
    assert extract.assess(noisy, row)["same_clock"]["additional_sample_ns"] == list(
        extract.TIMES[2:4]
    )
    for x in (True, False):
        for y in (True, False):
            completed = deepcopy(row)
            for i, v in [(2, x), (3, y)]:
                completed["samples"][i]["effort_uNm"] = 0 if v else spec["reference_uNm"]
            assert extract.assess(noisy, completed)["outcome"] in ("supported", "rejected")
    row["samples"][0]["effort_uNm"] = spec["reference_uNm"]
    # Both histories lose slot 1. The known inversion guarantees the
    # later observed slot 2 was correct, so no further reading is needed.
    confident = extract.assess(noisy, row)
    assert confident["outcome"] == "rejected" and confident["same_clock"] is None
