"""Locate the deadline crossings in the eight exposed N122 interruptions."""

from collections import Counter

from nisayon.engine.contact_rules import same

from ..ricci_state import pins, study
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.review import checked
from .diagnose import diagnose, observe


def terminal():
    base = study.HERE / "evidence"
    panel = base / "panel"
    pins_by_trial = checked(panel / "index.json", pins.PANEL)["trials"]
    report = checked(base / "report.json", pins.REPORT)
    result = []
    for trial in report["trials"]:
        if trial["measured"]["outcome"] != "unresolved":
            continue
        i = trial["index"]
        packet = checked(panel / f"{i:02}.json.gz", pins_by_trial[i])
        record = packet["record"]
        same(len(record["events"]), trial["ticks"], "changed horizon")
        for event in record["events"][-3:]:
            tick = event["tick"]
            start = record["origin"] + tick * PERIOD
            sample = observe(event, packet["taken"][tick], start)
            same(event["issued"]["accept"], False, "not a terminal fallback")
            slot = event["job"]
            if slot is None:
                stage = "driver" if sample.prepare > PERIOD else "queue"
            else:
                same(slot["validated"] > start + PERIOD, True, "expected late validation")
                if slot["reply"]["entry"] > start + PERIOD:
                    stage = "before entry"
                elif slot["reply"]["returned"] > start + PERIOD:
                    stage = "during call"
                else:
                    stage = "after return"
            result.append((i, tick, stage, diagnose(sample)))
    return result


if __name__ == "__main__":
    rows = terminal()
    print("Crossings", dict(Counter(r[2] for r in rows)))
    print("Timing signatures", dict(Counter(r[3] for r in rows)))
    for row in rows:
        print(*row)
