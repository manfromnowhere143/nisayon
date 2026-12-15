"""Exposed receiver diagnostic. No worker, simulator or OS imports in the reader."""

from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import digest, file_digest
from nisayon.qualification.models import fields

from ..ricci_timing.audit import monotone
from ..ricci_warning import live
from ..ricci_warning.cases import case
from .records import HERE


def sources():
    return live.binding() | {
        "service/" + n: file_digest(HERE / n)
        for n in ("PLAN.md", "acquire.py", "protocol.py", "records.py", "native.py", "replay.py")
    }


def assignments(plan):
    fields(
        plan,
        {
            "id",
            "free",
            "native",
            "piqp",
            "sources",
            "choice",
            "first_hold",
            "first_trace",
            "history",
        },
    )
    pin(plan["id"])
    live.validate_common(plan, sources)
    same(plan["history"], file_digest(HERE / "evidence/replay.json"), "history changed")
    require(plan["free"] >= 192 * 1024**2, "storage")
    require(all(type(plan[k]) is bool for k in ("first_hold", "first_trace")), "invalid ordering")
    out = []
    for session in range(4):
        for position in range(2):
            flip = bool(session % 2) ^ bool(position)
            delay = session < 2 and (plan["first_hold"] ^ flip)
            trace = session < 2 or (plan["first_trace"] ^ flip)
            out.append(
                case(2, "A", delay)
                | dict(
                    trial=len(out),
                    plan=digest(plan),
                    session=session,
                    name="2A-" + str(int(delay)),
                    action="seat",
                    rule="original",
                    instrument_backup=trace,
                )
            )
    return out


def quiet(sample):
    return (
        sample["idle_percent"] >= 70
        and sample["power"] == "Battery Power"
        and not sample["warning"]
    )


def check_capture(packet, spec):
    events = packet["record"]["events"]
    marks = packet["backup_bounds"]
    if spec["instrument_backup"]:
        for row, pair in zip(events, marks, strict=True):
            first, last = pair
            monotone(row["latched"], first, last, row["prepared"])
    else:
        same(marks, None, "instrumentation on control")
    for _, times, _ in packet["jobs"]:
        same(times["warning"][2:], [None, None], "unexpected intervention")
    before = packet["preflight"]
    integer(len(before), 1, 20)
    require(quiet(before[-1]) and not any(map(quiet, before[:-1])), "preflight not respected")
    monotone(
        *(x["sample_ns"] for x in before),
        packet["record"]["origin"],
        events[-1]["selected"],
        packet["after"]["sample_ns"],
    )
    same(spec["session"], spec["trial"] // 2, "session changed")
    integer(packet["session_pid"], 1, 2**31 - 1)
    same(packet["session_pid"], packet["processes"][0], "driver identity")
