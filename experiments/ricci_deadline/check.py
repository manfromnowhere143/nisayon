"""Verify the N123 publication. Replay is required for the two decisions."""

import argparse

from nisayon.engine.contact_rules import require, same

from ..ricci_timing.review import checked
from . import compare, confirm, constraints, contrast, review, sharing

BASE = sharing.HERE / "evidence"
DIAGNOSTIC_INDEX = "303f005e158cd2c643e3072edebf722cc51a2686b872b10bad8768b6961f4347"
FRESH_INDEX = "237498fc04f7f26fd320b099d926e45c61d6607e45b3801682a1b6c16152088f"
FRESH_REPORT = "126b69e582d1d9e392981ce3cafa9721df8cad2a6dcc61f237971ba8ee9d3882"
SENSITIVITY = "5ee8e3e673efc50e39c7b91380daef73efd1f07bb8ca79cc5296e864a26d8edb"
CONSTRAINTS = "eb340727a3a8a94eeb717ffae6cf6245a1a7b14d0160a7abe84245e971f4a601"


def check(replay=False):
    results = {}
    for name, reader, index, report in [
        ("diagnosis", review.review, DIAGNOSTIC_INDEX, sharing.DIAGNOSIS),
        ("development", compare.review, confirm.DEVELOPMENT, confirm.REPORT),
        ("confirmation", compare.review, FRESH_INDEX, FRESH_REPORT),
    ]:
        expected = checked(BASE / (name + ".json"), report)
        actual = reader(BASE / name, index, replay)
        same(actual, expected if replay else expected | {"decision": None}, "report mismatch")
        results[name] = actual
    require(
        (sharing.HERE / "clocks.svg").read_bytes() == contrast.chart(contrast.calls()),
        "changed figure",
    )
    fixed = checked(BASE / "sensitivity.json", SENSITIVITY)
    same(fixed["panel"], FRESH_INDEX, "wrong follow-up")
    if replay:
        from .sensitivity import study

        same(study(), fixed, "post hoc reconstruction changed")
    constraints.review(checked(BASE / "constraints.json.gz", CONSTRAINTS), replay)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    data = check(parser.parse_args().replay)
    for panel, record in data.items():
        trials = record["trials"]
        print(panel, len(trials), "attempts", sum(t["ticks"] for t in trials), "intervals")
    for rule in ("batch", "fixed", "budget"):
        rows = [x for x in data["confirmation"]["trials"] if x["rule"] == rule]
        print(rule, sum(x["task"] for x in rows), "tasks", sum(x["joint"] for x in rows), "joint")
    print("Nine terminal vetoes checked against six distinct constraint systems")
    if data["confirmation"]["decision"] is None:
        print("Decisions withheld pending native replay")
    else:
        print("Six post hoc simulations reproduced")
        print("Diagnostic criteria met", data["diagnosis"]["decision"]["pass"])
        print("Further testing", data["confirmation"]["decision"]["further_testing"])


if __name__ == "__main__":
    main()
