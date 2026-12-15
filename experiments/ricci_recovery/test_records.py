"""Cross-check the reported trial units and the exploratory exclusions."""

from ..ricci_timing.review import checked
from . import confirm, evaluate, pins, report


def test_recount_from_receipts_and_traces():
    observed = report.check()
    assert observed["decision"] is None
    rows = observed["trials"]
    decision = evaluate.decide(rows)
    assert decision == checked(confirm.BASE / "confirmation.json", pins.REPORT)["decision"]
    assert decision["further_testing"] is None
    table = report.summarize(rows)
    assert sum(r["ticks"] for r in table.values()) == 20281
    assert [len(r["complete"]) for r in table.values()] == [6, 6, 6, 5]
    assert decision["pairs"]["CA"]["ties"] == decision["pairs"]["CB"]["ties"] == 8
    assert decision["pairs"]["DA"]["new_violations"] == [2, 5]
    for arm, attempts, applied, matches in (("B", 13, 6, [1, 2, 4, 5]), ("C", 12, 12, [2, 4, 5])):
        data = table[arm]
        assert data["second_solves"] == attempts
        assert data["second_qualified"] == data["second_applied"] == applied
        assert data["second_late"] == data["second_after_cutoff"] == 0
        matched = []
        for i in range(0, len(rows), 4):
            block = {r["policy"]: r for r in rows[i : i + 4]}
            if evaluate.matched(block[arm], block["A"]):
                matched.append(block["A"]["block"])
                assert block["A"]["measured"]["outcome"] == "supported"
        assert matched == matches


def test_clock_probes_are_single_calls():
    report.followup()
    probes = checked(confirm.BASE / "edges.json", pins.EDGES)["calls"]
    assert [p["qp"]["route"] for p in probes] == [
        "rescue",
        "reserve",
        "expired",
        "setup_overrun",
        "overrun",
        "overrun",
    ]
    assert probes[-1]["elapsed_ns"] >= 41_000_000
    assert probes[-1]["candidate"] == probes[0]["candidate"] != probes[0]["before"]
    assert not any(p["accept"] for p in probes[1:])


def test_exploratory_falls_reproduce_both_measured_histories():
    observed = checked(confirm.BASE / "confirmation.json", pins.REPORT)["trials"]
    pairs = checked(confirm.BASE / "falls.json", pins.FALLS)["pairs"]
    assert len(pairs) == 8
    for pair in pairs:
        on_time, lost = pair["on_time"], pair["late"]
        assert on_time["measured"]["outcome"] == "supported"
        assert pair["first_change"]["applied"] == lost["delay"][0] + 1
        if lost["policy"] == "D":
            live = next(r for r in observed if r["block"] == lost["block"] and r["policy"] == "D")
            assert lost["history"] == live["history"]
            assert lost["measured"] == live["measured"]
            assert "fall" in live["measured"]["violations"]
        else:
            assert lost["measured"]["outcome"] == "supported"
