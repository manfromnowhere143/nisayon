"""Audit command starts, temporary commands and worker memory from the clock records."""

import gzip
from itertools import combinations
from pathlib import Path

from nisayon.engine.command_delivery import review_deliveries
from nisayon.engine.io import decode_json

from .occupancy import sources
from .recovery import WINDOW
from .review import checked, load
from .session import MAX_STEPS, PERIOD_NS

WORKER_SHA256 = "4a3316e51af3203edd4683e44c9aa24d1f9cc4437106cc6ace4ca15a35bf5740"


def records():
    path = Path(__file__).with_name("evidence") / "occupancy.json.gz"
    return decode_json(gzip.decompress(checked(path, WORKER_SHA256)))


def _check_clock(row):
    events = row["events"]
    slots = row["reserved"]
    releases = row["releases"]
    if not WINDOW[0] < releases <= MAX_STEPS or len(events) != releases - WINDOW[0]:
        raise ValueError("incomplete worker history")
    origin = WINDOW[0]
    states = review_deliveries(
        PERIOD_NS,
        (
            (
                e["tick"] - origin,
                e["duration_ns"],
                None if e["source"] is None else e["source"] - origin,
            )
            for e in events
        ),
    )
    last, count = None, 0
    for e, state in zip(events, states, strict=True):
        t = e["tick"]
        duration = 30_000_000 if t in WINDOW and t not in slots else PERIOD_NS
        if state == "busy":
            duration = None
        else:
            last = e["sensor"]
        if state != e["state"] or e["duration_ns"] != duration:
            raise ValueError("wrong service or worker state")
        if e["sensor"] != 10 * t - 2 or e["worker_sensor"] != last:
            raise ValueError("worker advanced on a skip or missed a started observation")
        count = 0 if e["source"] is not None else count + 1
        if count != e["refusals"] or (count >= 3 and t != releases - 1):
            raise ValueError("wrong refusal history")
    outcome = row["outcome"]
    if count >= 3:
        if (
            outcome["execution_end"] != "protective_continuation_exhausted"
            or not outcome["censored"]
            or outcome["completed"]
        ):
            raise ValueError("exhaustion misclassified")
    elif outcome["execution_end"] == "protective_continuation_exhausted" or (
        outcome["completed"]
        and (
            releases != MAX_STEPS
            or outcome["censored"]
            or not all(outcome["prerequisites"].values())
        )
    ):
        raise ValueError("invalid completion or unexplained termination")
    return {
        "reserved": slots,
        "started": [e["tick"] for e in events if e["tick"] in slots and e["state"] != "busy"],
        "jobs": len(events) - states.count("busy"),
        "skips": states.count("busy"),
        "refusals": sum(e["source"] is None for e in events),
    }


def audit(packet, old):
    if packet["sources"] != sources() or packet["boundary_sha256"] != old["boundary_sha256"]:
        raise ValueError("changed study, clock or reset")
    expected = [list(s) for n in range(3) for s in combinations(WINDOW, n)] + [list(WINDOW)]
    completed, lost, gained, counts = [], [], [], []
    prior = [*old["assignments"], old["all_timely"]]
    for slots, earlier, row in zip(expected, prior, packet["rows"], strict=True):
        if slots != row["reserved"] or slots != earlier["timely"]:
            raise ValueError("missing or wrong assignment")
        counts.append(_check_clock(row))
        if slots == list(WINDOW):
            if any(earlier[k] != row[k] for k in ("motion_sha256", "outcome")):
                raise ValueError("wrong nominal control")
            continue
        before, after = earlier["outcome"]["completed"], row["outcome"]["completed"]
        if after:
            completed.append(slots)
        if before != after:
            (lost if before else gained).append(slots)
    selected = [s for s in completed if len(s) == 2][:1] + lost[:1]
    for slots, repeat in zip(selected, packet["fresh"], strict=True):
        original = packet["rows"][expected.index(slots)]
        if repeat["reserved"] != slots or repeat["timeline_sha256"] != original["timeline_sha256"]:
            raise ValueError("fresh repeat differs")
    return {"completed": completed, "lost": lost, "gained": gained, "suffixes": counts}


def review_worker():
    return audit(records(), decode_json(load()["recovery.json"]))
