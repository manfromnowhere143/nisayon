"""Check phase, selection and sensor alignment without simulator privileges."""

from math import dist
from statistics import median

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest

from ..ricci_timing.contract import startup
from ..ricci_timing.review import checked
from .cases import DATA, crosscheck
from .pins import TRACE


def check_rows(rows, initial, delay):
    pending = startup(initial)
    for j, row in enumerate(rows):
        same([j, digest(pending)], [row["tick"], row["applied"]], "wrong latch")
        pending = row["selected"]
        same(row["age_ns"], 22_000_000 if j in delay else 20_000_000, "changed calendar")
        same(pending["accept"], not row["reasons"] and j not in delay, "wrong choice")
        if pending["accept"]:
            same(pending["torque"], row["offered"], "proposal changed")
        s = row["sensor"]
        if not j:
            require(s is None and row["compares_to"] is None, "spurious startup packet")
            continue
        same(
            [s["tick"], round(s["acquired_s"] * 1e9), round(s["delivered_s"] * 1e9)],
            [10 * j - 2, 20_000_000 * j - 4_000_000, 20_000_000 * j],
            "wrong sensor time",
        )
        expected = None
        if j >= 2 and s["valid"][2]:
            r = rows[j - 2]
            if (
                r["selected"]["accept"]
                and r["prediction"] is not None
                and r["selected"]["torque"] == r["proposal"]
            ):
                expected = j - 2
        same(row["compares_to"], expected, "unapplied prediction")


def summarize(entry, raw):
    rows = raw["rows"]
    check_rows(rows, raw["initial"], entry["delay"])
    same(len(rows), entry["measured"]["ticks"], "incomplete trace")
    crosscheck(entry["block"], entry["policy"], bool(entry["delay"]), entry)
    t = next(
        j for j, r in enumerate(rows) if r["estimate"] and r["estimate"]["task_phase_s"] >= 6 - 1e-9
    )
    group = rows[t : t + 50]
    bad = [r for r in group if not r["estimate"]["contact_reliable"][0]]
    lost = bad[0]["tick"] if bad else None
    if "fall" in entry["measured"]["violations"]:
        from .pins import WINDOWS

        index = checked(DATA / "windows/index.json", WINDOWS)
        plan = checked(DATA / "windows/plan.json", index["plan"])
        ticks = [j for name, j, a in plan["tasks"] if name == entry["name"] and a == "seat"]
        same([t, lost], [ticks[1], ticks[3]], "changed time grid")
    force = []
    moment = []
    for r in group:
        i = r["compares_to"]
        if i is not None:
            proposed = rows[i]["prediction"][0]
            sensed = r["sensor"]["foot_wrench"][0]
            force.append(dist(proposed[:3], sensed[:3]))
            moment.append(dist(proposed[3:], sensed[3:]))
    first = rows[t]
    return dict(
        name=entry["name"],
        outcome=entry["measured"]["outcome"],
        transfer=t,
        left_load_N=first["sensor"]["foot_wrench"][0][2],
        forecast_N=first["prediction"][0][2] if first["prediction"] is not None else None,
        gyro_change=abs(first["sensor"]["gyro"][0] - rows[t - 2]["sensor"]["gyro"][0]),
        first_unreliable=lost,
        unreliable_in_50=len(bad),
        unloaded_in_50=sum(r["estimate"]["innovations"][0]["nis"] is None for r in bad),
        first_alarm=next((r["tick"] for r in rows if r["belief"]["trigger"]), None),
        matched_in_50=len(force),
        median_error_N=median(force),
        median_error_Nm=median(moment),
        matched=sum(r["compares_to"] is not None for r in rows),
    )


def run():
    folder = DATA / "trace"
    index = checked(folder / "index.json", TRACE)
    return [
        summarize(e, checked(folder / (e["name"] + ".json.gz"), e["sha"])) for e in index["trials"]
    ]


if __name__ == "__main__":
    from pathlib import Path
    from sys import argv

    from nisayon.engine.io import write_json

    write_json(Path(argv[1]), run())
