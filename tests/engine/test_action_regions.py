"""Closed-loop arithmetic, independent lower bounds and the published Lift records."""

import itertools
import math
from dataclasses import replace

import pytest

from examples.qualification.lift_threshold import check, delay, exclusion, review_transfer, run
from nisayon.engine import lift_conflict
from nisayon.engine import lift_regions as reader
from nisayon.engine.action_regions import Region, ThresholdSender, check_path
from nisayon.engine.io import canonical_bytes, decode_json, file_digest
from nisayon.engine.threshold_cover import Cover, minimal_cover, verify_cover
from nisayon.qualification.bundle import _read_bundle

RESULTS = review_transfer.RESULT


def vector(x):
    return [0.0] * 6 + [x]


def direct(initial, t):
    # A feedback path. The next proposal depends on the received action.
    actions = []
    sent_at = -2
    for i, offset in enumerate(initial):
        old = actions[-1][1][-1] if actions else 0.0
        q = max(-1.0, min(1.0, offset - old / 2))
        if i - sent_at == 2 or abs(q - old) > t:
            sent_at = i
        actions.append((vector(q), vector(q if sent_at == i else old), sent_at == i))
    return actions


def test_regions_match_direct_feedback_with_recomputed_futures():
    # Exhaust the action offsets and the complete partition, then challenge
    # both boundaries and the next float on each side with the other rule.
    for offsets in itertools.product((-1.0, 0.25, 1.0), repeat=4):
        t = 0.0
        while t is not None:
            rows = direct(offsets, t)
            sender = ThresholdSender(t)
            for q, out, sent in rows:
                assert sender.step(q) == (sent, out)
            r = check_path(*zip(*rows, strict=True), threshold=t)
            assert r == sender.region and r.first == t
            assert rows == direct(offsets, r.last)
            if t > 0.0:
                assert rows != direct(offsets, math.nextafter(t, 0.0))
            t = r.next_threshold
            if t is not None:
                assert rows != direct(offsets, t)


def test_exact_equality_refresh_and_no_alias():
    sender = ThresholdSender(0.25)
    q = vector(0.0)
    out = sender.step(q)[1]
    q[-1], out[-1] = -0.5, 0.75
    assert sender.step(vector(0.25)) == (False, vector(0.0))
    assert sender.step(vector(0.25)) == (True, vector(0.25))
    assert sender.region == Region(0.25, 2.0)


def test_extreme_neighbors_and_signed_zero():
    tiny = math.nextafter(0.0, 1.0)
    proposals = [vector(0.0), vector(tiny)]
    assert check_path(proposals, proposals, [True, True], threshold=0.0) == Region(0.0, 0.0)
    with pytest.raises(ValueError, match="issued vector"):
        check_path([vector(0.0)], [vector(-0.0)], [True], threshold=0.0)
    sender = ThresholdSender(2.0)
    sender.step(vector(-1.0))
    assert not sender.step(vector(1.0))[0]
    assert sender.region == Region(2.0, 2.0)


@pytest.mark.parametrize("x", [True, 1, None, math.inf, -math.inf, math.nan, -0.1, 2.01])
def test_invalid_argument(x):
    with pytest.raises(ValueError):
        ThresholdSender(x)
    with pytest.raises(ValueError):
        ThresholdSender(0.1).step(vector(x if x != -0.1 else -1.1))


@pytest.mark.parametrize(
    "bits",
    [
        [True, False, False],
        [False, True, False],
        [True, True, True],
        [True, False, 1],
        [True],
        [True, False, True, True],
    ],
)
def test_wrong_bits_or_lengths(bits):
    q = [vector(0.0)] * 3
    with pytest.raises(ValueError):
        check_path(q, q, bits, threshold=0.0)


def test_exhaustive_lattice_against_subset_minimum():
    # Four cells cover [0,2], one of them just a single representable setting.
    points = [0.0, 0.5, math.nextafter(0.5, 1.0), 1.0]
    intervals = [
        Region(a, math.nextafter(points[j + 1], 0.0) if j < 3 else 2.0)
        for i, a in enumerate(points)
        for j in range(i, 4)
    ]
    for mask in range(1 << len(intervals)):
        data = {str(i): r for i, r in enumerate(intervals) if mask >> i & 1}
        proof = minimal_cover(data)
        subsets = {0: 0}
        union = 0
        for r in data.values():
            bitset = sum(1 << i for i, t in enumerate(points) if r.contains(t))
            union |= bitset
            for value, n in list(subsets.items()):
                subsets[value | bitset] = min(n + 1, subsets.get(value | bitset, 99))
        assert len(proof.chosen) == subsets[union]
        assert verify_cover(data, proof) == (union == 15)
        for i, t in enumerate(points):
            assert any(g.contains(t) for g in proof.gaps) == (union >> i & 1 == 0)


def test_unsupported_minimum_and_single_float_gap():
    data = {"a": Region(0.0, math.nextafter(1.0, 0.0)), "b": Region(math.nextafter(1.0, 2.0), 2.0)}
    proof = minimal_cover(data)
    assert proof.gaps == (Region(1.0, 1.0),)
    with pytest.raises(ValueError, match="coverage"):
        verify_cover(data, replace(proof, gaps=()))
    with pytest.raises(ValueError, match="multiple"):
        verify_cover({**data, "both": Region(0.0, 2.0)}, Cover(proof.chosen, proof.witnesses, ()))


def read(name):
    schema, pin = check.PINS[name]
    _, data, sha = _read_bundle(
        RESULTS / f"{name}.nisayon.zip", schema=schema, identity_field="protocol_sha256"
    )
    assert sha == pin
    return data


def test_all_archives_and_script_comparator():
    result = check.review(RESULTS)
    assert result["ordinary"] == {
        "episodes": 488,
        "zero_delay_minimum": 28,
        "triple_minimum": 38,
        "triple_violations": 39,
        "all_checked_results_agree": True,
    }
    assert result["each_pair_separately"] and result["joint_without_delay_limit"] == "infeasible"
    assert result["panel"]["selected"]["met_rule"] is False
    assert len(result["panel"]["selected"]["later_when_both_finish"]) == 6


def test_review_pin():
    with pytest.raises(ValueError, match="pin mismatch"):
        reader.review(RESULTS / "lift.nisayon.zip", expected_sha256="0" * 64)


def test_new_checksums_cannot_relabel_a_failed_lift(tmp_path):
    data = read("lift")
    report = decode_json(data.pop("assessment.json"))
    report["always"][2]["completed"] = True
    path = tmp_path / "altered.nisayon.zip"
    path.write_bytes(run.archive(data, report, reader.PROTOCOL, reader.SCHEMA))
    with pytest.raises(ValueError, match="assessment disagrees"):
        reader.review(path, expected_sha256=file_digest(path))


def test_local_edits_to_path_or_effective_inputs_fail():
    files = read("lift")
    key = "evidence/cover/0-0.json"
    r = decode_json(files[key])
    r["rows"][0][1][-1] = 0.125
    with pytest.raises(ValueError, match="issued vector"):
        reader._measure(r)
    r = decode_json(files[key])
    r["rows"][-1][3] = 0.8 + 0.04
    with pytest.raises(ValueError, match="incomplete episode"):
        reader._measure(r)
    r = decode_json(files[key])
    r["rows"].pop()
    with pytest.raises(ValueError, match="incomplete episode"):
        reader._measure(r)
    r = decode_json(files[key])
    r["rows"][0][4] += 0.001
    with pytest.raises(ValueError, match="clock"):
        reader._measure(r)
    r = decode_json(files[key])
    r["region"][1] = 2.0
    files[key] = canonical_bytes(r)
    with pytest.raises(ValueError, match="region"):
        reader._solve(files, True)


def test_copied_future_and_pre_split_divergence():
    files = read("lift")
    left, right = (decode_json(files[f"evidence/cover/0-{i}.json"]) for i in (0, 1))
    split = reader._split(left, right)
    right["rows"][split + 1 :] = left["rows"][split + 1 :]
    with pytest.raises(ValueError, match="covered path"):
        reader._match(right, decode_json(files["evidence/challenge/0-edge-1.json"]))
    right["rows"][0][5] = "0" * 64
    with pytest.raises(ValueError, match="prefix"):
        reader._split(left, right)


def test_wrong_context_reset_and_missing_reservation():
    files = read("lift")
    identity = decode_json(files["evidence/identity.json"])
    identity["sources"]["gate"] = "1" * 64
    with pytest.raises(ValueError, match="producer"):
        reader._context(identity)
    key = "evidence/cover/0-1.json"
    files[key] = canonical_bytes({**decode_json(files[key]), "reset": "1" * 64})
    with pytest.raises(ValueError, match="reset"):
        reader._solve(files, True)
    transfer = read("transfer")
    transfer.pop("assessment.json")
    transfer.pop("evidence/reservations.json")
    with pytest.raises(ValueError, match="unexpected transfer"):
        review_transfer.assess(transfer)


def test_missing_adverse_path_cannot_improve_the_bound():
    files = read("exclusion")
    files.pop("assessment.json")
    files.pop("evidence/discover/0.json")
    with pytest.raises(ValueError, match="missing evidence"):
        exclusion.assess(files, RESULTS / "transfer.nisayon.zip")
    with pytest.raises(ValueError, match="pin mismatch"):
        delay.review(RESULTS / "delay.nisayon.zip", exclusion.TRANSFER, RESULTS)


def test_short_verifier_checks_proof_without_search_or_producer_labels(monkeypatch):
    def no_search(*args, **kwargs):
        raise AssertionError("review must not solve the search problem again")

    monkeypatch.setattr(exclusion, "minimal_cover", no_search)
    monkeypatch.setattr(delay, "analyze", no_search)
    context, proof, packets = lift_conflict._load(RESULTS, check.PINS["triple"][1])
    for files in packets.values():
        files.pop("assessment.json")
    result = lift_conflict._verify(context, proof, packets)
    assert result["minimum_cover_size"] == 38
    assert result["each_pair_passes_separately"]
    assert result["joint_even_if_delay_allowed"] == "infeasible"
    assert result["deployment_decision"] == "unresolved"
    # Drop the last witness as well as its interval to preserve the claimed cardinality.
    incomplete = {k: v[:-1] for k, v in proof.items()}
    with pytest.raises(ValueError, match="coverage"):
        lift_conflict._verify(context, incomplete, packets)


def test_short_verifier_cannot_borrow_a_budget_or_change_a_reset():
    context, proof, packets = lift_conflict._load(RESULTS, check.PINS["triple"][1])
    key = "evidence/transfer/220021-always.json"
    baseline = decode_json(packets["transfer"][key])
    baseline["reset"] = "0" * 64
    packets["transfer"][key] = canonical_bytes(baseline)
    with pytest.raises(ValueError, match="reset"):
        lift_conflict._verify(context, proof, packets)


def test_wrong_parent_bytes_are_rejected_even_with_a_new_final_pin(tmp_path):
    for name in ("transfer", "exclusion", "delay"):
        (tmp_path / f"{name}.nisayon.zip").symlink_to(RESULTS / f"{name}.nisayon.zip")
    data = read("triple")
    assessment = decode_json(data.pop("assessment.json"))
    assessment["delay_sha256"] = "2" * 64
    leaf = tmp_path / "triple.nisayon.zip"
    leaf.write_bytes(
        run.archive(data, assessment, lift_conflict._CHAIN[0][1], check.PINS["triple"][0])
    )
    with pytest.raises(ValueError, match="delay pin"):
        lift_conflict.review(tmp_path, expected_sha256=file_digest(leaf))


def test_portable_index_and_terminal_record_account_for_the_same_panel():
    # The older cross-lane audit knows about development assignments and
    # legacy corrections. This transfer is observed, not a legacy confirmation.
    from nisayon.engine.conditions import HISTORY_PATH, evidence_conditions

    frozen = RESULTS / "frozen-suite.json"
    bound = evidence_conditions(frozen)
    entries = decode_json((review_transfer.ROOT / HISTORY_PATH).read_bytes())["entries"]
    (entry,) = [item for item in entries if item["evidence"]["sha256"] == file_digest(frozen)]
    assert entry["status"] == "assigned_development_all_spent_including_unused"
    assert entry["namespace"] == bound["namespace"]
    result = review_transfer.review(RESULTS / "transfer.nisayon.zip", exclusion.TRANSFER)
    assert entry["seeds"] == bound["seeds"] == result["assigned_seeds"]
    assert result["first_development_panel"]
    assert result["cost"]["phases"]["transfer"]["calls"] == len(entry["seeds"]) * 4


def test_two_adjacent_settings_split_at_the_clipped_gripper_proposal():
    # Direct observations at both settings. Rounding either decimal to 2
    # would erase the only disagreement that starts these two futures.
    low = decode_json(read("delay")["evidence/edges/8.json"])
    high = decode_json(read("triple")["evidence/triple/10.json"])
    assert low["seed"] == high["seed"] == 220026
    assert low["context"] == high["context"] and low["reset"] == high["reset"]
    assert low["threshold"] == math.nextafter(2.0, 0.0)
    assert high["threshold"] == 2.0
    i = reader._split(low, high)
    assert i == 29
    before = high["rows"][i - 1][1]
    proposal = low["rows"][i][0]
    assert (before[-1], proposal[-1]) == (-1.0, 1.0)
    assert all(abs(x - y) < 2.0 for x, y in zip(before[:-1], proposal[:-1], strict=True))
    assert low["rows"][i][2] is True and high["rows"][i][2] is False
    assert low["rows"][i][3] == high["rows"][i][3]
    assert max(r[3] for r in low["rows"]) < 0.8 + 0.04
    assert reader._measure(low)[1] == {"completed": False, "calls": 60, "updates": 31}
    assert reader._measure(high)[1] == {"completed": True, "calls": 41, "updates": 21}
