"""Exercise negative evidence and the paired direction without a live clock."""

from copy import deepcopy
from dataclasses import replace

import pytest

from experiments.ricci_schedule import figure, tables
from experiments.ricci_schedule.archive import attest, cost
from experiments.ricci_schedule.contrasts import contrast, decisions
from experiments.ricci_schedule.events import rows
from experiments.ricci_schedule.host import transitions
from experiments.ricci_schedule.metrics import tails
from experiments.ricci_schedule.pins import ASSESSMENT
from experiments.ricci_schedule.protocol import DATA, HERE
from experiments.ricci_schedule.reader import Reader
from experiments.ricci_schedule.report import repeat
from experiments.ricci_schedule.rules import outcome
from experiments.ricci_timing.review import checked


@pytest.fixture(scope="module")
def reader():
    return Reader.published()


@pytest.fixture(scope="module")
def score():
    return checked(DATA / "assessment.json", ASSESSMENT)


def test_order_independent_effect():
    ref = dict(
        mode="trace",
        trial=0,
        task=True,
        joint=True,
        cpu_ns=10,
        elapsed_ns=30,
        intervals=2,
        peak_rss=1,
    )
    alt = ref | dict(mode="short", trial=1, task=False, joint=False, cpu_ns=9, intervals=1)
    pair = dict(
        phase="wait", block=7, challenge="ordinary", matched=True, both_reached=True, valid=True
    )
    for order in ([0, 1], [1, 0]):
        d = contrast([ref, alt], pair | dict(trials=order))
        assert d["joint"] == d["task"] == -1
        assert d["ratios"] == dict(cpu_ns=1.8, elapsed_ns=2.0, peak_rss=1.0)


def test_disagreement_retained(score):
    d = score["decision"]
    assert decisions(score["trials"], score["chronological_pairs"], d["interference"]) == d
    assert d["frozen_chronology"]["instrumentation_disagreement"]
    assert not d["guards_by_treatment"]["complete_pairs"]
    assert not d["requires_resolution_test"] and not d["promote"]
    assert not decisions(score["trials"], score["chronological_pairs"], [1])["guards_by_treatment"][
        "power_clear"
    ]
    with pytest.raises(ValueError):
        decisions(score["trials"][:-1], score["chronological_pairs"], [])


def test_absent_breakdown_and_absent_final_latch(reader):
    r = reader.interval(0, 799)
    assert r["raw"] is r["following"] is r["next_simulated_input_nm"] is None
    assert r["host_since_release_ns"]["next_latch"] is None
    assert r["measured_motor_torque"] is None


def test_unreached_is_retained(reader):
    p, _ = reader.read(5)
    r = outcome(p)
    assert not r["reached"] and r["focus"] is None
    assert r["empty"] == [22, 23]
    assert r["measured"]["outcome"] == "unresolved"
    with pytest.raises(ValueError):
        reader.interval(5, 31)


@pytest.mark.parametrize("trial", [16, 17])
def test_held_return_is_a_real_empty_slot(reader, trial):
    r = reader.interval(trial, 489)
    n = r["following"]
    assert n["stamp"]["tick"] == 4898
    assert n["queued_ns"] < 20_000_000 < 40_000_000 < n["retrieved_ns"]
    assert n["choice"] == "none"
    late = reader.interval(trial, 490)
    assert late["qualified"] is None and late["simulated_selection"] is not None
    assert late["first_empty_through_tick"] == 490


def test_trace_omission_and_cross_wiring(reader):
    p, _ = reader.read(5)
    lane = p["observer"]["lanes"]["loop"]
    for mutation in ("loss", "actor", "time", "event"):
        q = deepcopy(p)
        loop = q["observer"]["lanes"]["loop"]
        if mutation == "loss":
            loop["dropped"] = 1
        elif mutation == "actor":
            loop["thread"] = p["observer"]["children"][0]["thread"]
        elif mutation == "time":
            loop["events"][-1][3] = 0
        else:
            loop["events"].pop()
        with pytest.raises(ValueError):
            rows(q)
    assert not lane["dropped"]
    with pytest.raises(ValueError):
        attest(reader.study, p, reader.witness["trials"][4])
    p["measurement"]["peak_rss"] -= 1
    with pytest.raises(ValueError):
        cost(p)


def test_packet_substitution(reader):
    records = list(reader.study.records)
    records[5] = records[4]
    with pytest.raises(ValueError):
        replace(reader.study, records=records).load(5)


def test_nearest_rank_and_continuous_clock_bin():
    stats = tails({"v": range(1, 1001)})["v"]
    assert stats == dict(n=1000, p50=500, p95=950, p99=990, p999=999, max=1000)
    prefix = "1970-01-01 02:00:01 +0200   "
    events = transitions(
        [prefix + s + "  reason" for s in ("Wake Requests", "Sleep", "Wake", "DarkWake")],
        0,
        2_000_000_000,
    )
    assert list(events) == [[1, "Sleep"], [1, "Wake"], [1, "DarkWake"]]


def test_reproduction(score):
    assert figure.render(score) == (HERE / "timing.svg").read_text()
    assert tables.render(score) == (HERE / "MEASUREMENTS.md").read_text()
    prior = score["prior"]
    assert prior["onsets"] == dict(integrated=8, sealed=3, later=8)
    assert prior["unreached"] == [22, 25, 26, 27, 28]
    assert prior["possible_returns_ns"] == [20_010_000, 42_050_750]


def test_treatment_direction_preserves_a_real_loss(score):
    d = score["decision"]
    p = next(p for p in d["by_treatment"] if p["reference"] == 13)
    assert p["candidate"] == 12 and p["eligible"]
    assert p["joint"] == p["task"] == -1
    assert d["frozen_chronology"]["guards"]["retained"]
    assert not d["guards_by_treatment"]["retained"]
    assert not d["separate_receiver_pairs"]
    assert all(p["matched"] == p["common_inputs_and_jobs"] for p in score["chronological_pairs"])


def test_source_target_is_not_a_delivered_sample(score):
    for i in (29, 30):
        r = score["trials"][i]
        assert r["reached"] and r["focus"]["source_ns"] > 20_000_000
        assert r["focus"]["choice"] == "none" and not r["joint"]
    assert score["trials"][4]["expired"] == [706]


def test_holds_do_not_authorize_a_previous_observation(score):
    windows = [r["focus_window"] for r in score["trials"][18:22]]
    for w in windows[:2]:
        assert w["hold"][1] < w["capture"] < w["queued"]
    for w in windows[2:]:
        assert w["queued"] <= w["hold"][0] < 20_000_000
    for w in windows:
        assert 40_000_000 < w["integrated"] < w["next_sample"] < w["next_publication"]
        assert w["next_choice"] == "none"


def test_replay_cost_only(reader, tmp_path):
    import json

    repeat(DATA / "repeat.json")
    altered = deepcopy(reader.witness)
    altered["trials"][5]["history"] = altered["trials"][4]["history"]
    path = tmp_path / "swap.json"
    path.write_text(json.dumps(altered))
    with pytest.raises(ValueError, match="replay changed trials"):
        repeat(path)
