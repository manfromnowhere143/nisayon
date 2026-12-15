"""Known-bad clocks, false attribution and feedback controls for retained runs."""

from copy import deepcopy

import pytest

from ..ricci_timing.review import checked
from . import carry, message_review, review
from .protocol import HERE

ROOT = HERE / "evidence"


@pytest.fixture(scope="module")
def panel():
    from .pins import INDEX

    return checked(ROOT / "index.json", INDEX)


@pytest.fixture(scope="module")
def pending(panel):
    return checked(ROOT / "16.json.gz", panel["trials"][16])


def test_queue_expiry_is_not_a_worker_update(panel, pending):
    r = review.inspect(pending, panel["plan"], 16)
    assert r["ticks"] == 800 and r["events"]["expired"] == [230]
    assert r["events"]["queued"] == [231]
    assert r["clocks"]["229"]["ready"] > 40_000_000
    assert r["clocks"]["231"]["validated"] < 20_000_000
    assert r["window"][5:7] == ["expired", "accepted"]


@pytest.mark.parametrize(
    "damage",
    [
        "wrong_load",
        "short_delay",
        "stale",
        "premature",
        "changed_input",
        "actuation",
        "wrong_start",
        "truncated",
        "out_of_order",
        "bad_velocity",
    ],
)
def test_tampered_pending_records(panel, pending, damage):
    packet = deepcopy(pending)
    rec = packet["record"]
    rows = rec["events"]
    job = rows[229]["job"]
    if damage == "wrong_load":
        packet["background"] = {}
    elif damage == "short_delay":
        job["reply"]["sent"] = rec["origin"] + 229 * 20_000_000 + 40_999_999
    elif damage == "stale":
        rows[230]["job"] = rows[231]["job"]
    elif damage == "premature":
        packet["taken"][231] = job["ready"] - 1
    elif damage == "changed_input":
        rows[231]["sensor"] = "0" * 64
    elif damage == "actuation":
        rows[232]["applied"] = rows[231]["applied"]
    elif damage == "wrong_start":
        packet["taken"][225] = rows[225]["prepared"]
    elif damage == "truncated":
        packet["taken"].pop()
    elif damage == "out_of_order":
        rows[139], rows[140] = rows[140], rows[139]
    else:
        rows[229]["velocity"][0] = float("nan")
    with pytest.raises(ValueError):
        review.inspect(packet, panel["plan"], 16)


def test_weak_or_partial_background_is_detected(panel):
    p = checked(ROOT / "17.json.gz", panel["trials"][17])
    assert review.check_load(p, 1)
    p["background"]["cpu"] = 1
    assert not review.check_load(p, 1)
    p["background"]["start"] = p["record"]["origin"] + 1
    with pytest.raises(ValueError):
        review.check_load(p, 1)


def test_contrast_must_have_the_same_past_and_replay():
    from .pins import INDEX

    report = review.review(ROOT, INDEX)
    assert not report["native_replay"] and not report["pending_rescue"]
    rows = report["trials"]
    assert review.decision(rows, True)["pending_rescue"]
    assert not review.decision(rows, True)["dispatch_winners"]
    assert not review.decision(rows, True)["information"]
    rows[16]["incoming_229"] = None
    assert not review.decision(rows, True)["pending_rescue"]


def test_unmatched_skip_cannot_be_a_loss_due_to_dispatch(panel):
    trials = [
        review.inspect(checked(ROOT / f"{i}.json.gz", panel["trials"][i]), panel["plan"], i)
        for i in (18, 19)
    ]
    assert not review.matched(trials, 225)
    assert trials[1]["events"]["busy"] == [39]
    assert trials[1]["events"]["late"] == []
    assert trials[1]["ticks"] == 456


def test_warm_start_interventions_require_endpoints():
    from .pins import CARRY

    study = checked(ROOT / "carry.json.gz", CARRY)
    report = carry.review(study)
    assert len(report["matched"]) == 4
    study["trials"][0]["history"][-1][3] = "f" * 64
    with pytest.raises(ValueError):
        carry.review(study)


@pytest.mark.parametrize("damage", ["symbol", "feedback", "future", "coverage"])
def test_causal_feedback(panel, damage):
    from .pins import MESSAGES

    root = ROOT / "messages"
    index = checked(root / "index.json", MESSAGES)
    plan = index["plan"]
    assert plan["seed"] != panel["plan"]["seed"]
    i = next(i for i, c in enumerate(plan["order"]) if c["queued"] and c["pair"] == [227, 230])
    p = checked(root / f"{i:02}.json.gz", index["trials"][i])
    r = message_review.inspect(p, plan, i)
    if damage == "coverage":
        assert r["symbol"] == 3 and r["history"] == "-.+-.+"
        return
    if damage == "symbol":
        plan["order"][i]["symbol"] = 0
    elif damage == "feedback":
        p["history"] = "..+..+"
    else:
        p["taken"][226] = p["record"]["events"][226]["prepared"]
    with pytest.raises(ValueError):
        message_review.inspect(p, plan, i)


def test_same_opportunities_can_end_differently_across_sensor_draws(panel):
    from .pins import MESSAGES

    root = ROOT / "messages"
    index = checked(root / "index.json", MESSAGES)
    original = checked(ROOT / "18.json.gz", panel["trials"][18])["record"]
    controls = [checked(root / f"{i:02}.json.gz", index["trials"][i])["record"] for i in (2, 3)]

    def opportunities(record):
        return [
            r["job"] is not None
            and r["job"]["validated"] <= record["origin"] + (r["tick"] + 1) * 20_000_000
            for r in record["events"]
        ]

    assert len(original["events"]) == 800
    assert controls[0]["trace"]["hashes"]["states"] == controls[1]["trace"]["hashes"]["states"]
    for control in controls:
        assert len(control["events"]) == 348
        assert opportunities(control) == opportunities(original)[:348]
        assert control["events"][1]["sensor"] != original["events"][1]["sensor"]
        assert all(r["job"] and not r["job"]["reply"]["accept"] for r in control["events"][-3:])
