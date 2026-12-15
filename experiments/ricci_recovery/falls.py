"""After enrollment, isolate one lost reply on each reset where D fell."""

import argparse
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import write_json

from ..ricci_timing.loss import compare
from ..ricci_timing.review import checked
from . import confirm, panel, pins, sensitivity


def run():
    measured = checked(confirm.BASE / "confirmation.json", pins.REPORT)["trials"]
    index = checked(confirm.BASE / "confirmation/index.json", pins.INDEX)
    panel.validate(index["plan"])
    specs = panel.assignments(index["plan"])
    rows = []
    for live in measured:
        if live["policy"] != "D" or "fall" not in live["measured"]["violations"]:
            continue
        require(live["missed_starts"] == 0, "additional lost start")
        (tick,) = live["losses"]["deadline"]
        for spec in specs:
            if spec["block"] != live["block"]:
                continue
            paired = spec | {"delay": [], "pressure": []}
            clean, h, _ = sensitivity.execute(paired)
            lost, k, _ = sensitivity.execute(paired | {"delay": [tick]})
            if spec["policy"] == "D":
                same(lost["history"], live["history"], "different fall trajectory")
                same(lost["measured"], live["measured"], "different evaluation")
            same(h[:tick], k[:tick], "changed history before loss")
            same(h[tick][0], k[tick][0], "different input")
            same(h[tick][2:], k[tick][2:], "different plant at loss")
            change = compare(h, k)
            same(change["issued"], tick, "missing fallback")
            same(change["applied"], tick + 1, "wrong actuation delay")
            rows.append({"on_time": clean, "late": lost, "first_change": change})
            print(
                spec["block"],
                spec["policy"],
                tick,
                clean["measured"]["outcome"],
                lost["measured"]["outcome"],
                flush=True,
            )
    return {"report": pins.REPORT, "pairs": rows}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    write_json(args.out, run())
