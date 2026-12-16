"""Recount the parent without requiring private audit files or a new host experiment."""

from collections import Counter, defaultdict

from nisayon.engine.contact_rules import require, same

from ..ricci_receiver.pins import ASSESSMENT
from ..ricci_receiver.reader import Archive, worker_status
from ..ricci_receiver.review import followup
from ..ricci_receiver.score import paired
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import history
from ..ricci_timing.review import checked
from .events import crossing, decompose
from .metrics import tails
from .protocol import R
from .rules import groups

CASES = {
    7: range(489, 493),
    24: (197, 198),
    34: (724, 725, 726),
    9: (31, 241, 242, *range(345, 357)),
    15: (325,),
    17: (325,),
}


def path(p):
    return dict(
        block=p["spec"]["block"],
        motion=history(p["events"]),
        jobs={d["tick"]: d for d, _, _ in p["jobs"]},
    )


def prefix(a, b, j):
    same(a["block"], b["block"], "different reset")
    r = paired(a["motion"], b["motion"], j)
    first = next((k for k in range(j) if a["jobs"].get(k) != b["jobs"].get(k)), None)
    return r | dict(
        first_prior_job_difference=first, common_inputs_and_jobs=r["matched"] and first is None
    )


def parent(paths):
    archive = Archive.published()
    score = checked(R / "evidence" / "assessment.json", ASSESSMENT)
    same(score["index"], archive.study.index, "different parent score")
    losses, refine = followup(archive)
    runs = []
    cases = {}
    assigned = 0
    clock = defaultdict(list)
    for i, r in enumerate(score["trials"]):
        p, _ = archive.read(i)
        if i in CASES or i == 44:
            paths[i] = path(p)
        events = p["events"]
        focus = p["spec"]["focus"]
        empty = [j for j, e in enumerate(events) if e["choice"] == "none"]
        assigned += int(focus in empty)
        same([empty, p["measured"], i], [r["empty"], r["measured"], r["trial"]], "parent record")
        for block in groups([j for j in empty if j != focus]):
            j = block[0]
            require(j > 0, "unexpected empty startup")
            runs.append(
                dict(
                    trial=i,
                    tick=j,
                    length=len(block),
                    first=j == empty[0],
                    overlap=str(i) in score["power_overlap_excess_ns"],
                    crossing=crossing(events[j - 1], p["origin"] + (j + 1) * PERIOD),
                )
            )
        for j, e in enumerate(events):
            t = p["origin"] + j * PERIOD
            edge = t + PERIOD
            d = decompose(e, edge)
            for k, v in d.items():
                clock[k].append(v)
            if j + 1 < len(events):
                clock["next_latch_lag"].append(events[j + 1]["latched"] - edge)
            if j not in CASES.get(i, ()):
                continue
            item = dict(
                tick=j,
                choice=e["choice"],
                worker=worker_status(e, edge),
                issued=e["issued"]["accept"],
                veto=r["vetoes"].get(str(j)),
                published={k: s["published"] - t for k, s in e["stored"].items()},
                sample=e["sampled"] - t,
                integrated=e["integrated"] - t,
                sealed=e["sealed"] - t,
                selected=e["selected"] - t,
                **d,
            )
            cases.setdefault(str(i), []).append(item)
    a = cases["7"][0]
    returns = [20_010_000, 42_050_750]
    for s in returns:
        require(
            max(a["published"].values()) <= a["integrated"] <= PERIOD <= s <= a["sealed"],
            "excluded historical ordering",
        )
    same(score["trials"][15]["history"], score["trials"][17]["history"], "motion changed")
    return dict(
        assessment=ASSESSMENT,
        tasks=score["counts"],
        joint=score["joint"],
        sleep=score["power_overlap_excess_ns"],
        sensitivity=score["outside_power_windows"],
        unreached=[r["trial"] for r in score["trials"] if r["focus"] is None],
        assigned_empty=assigned,
        other_runs=runs,
        onsets=Counter(r["crossing"] for r in runs),
        cases=cases,
        possible_returns_ns=returns,
        tails=tails(clock),
        unsuccessful_schedules=[
            dict(step_us=g["step_ms"] * 1000, delay=t["delay"])
            for g in losses["groups"]
            for t in g["trials"]
            if t["measured"]["outcome"] != "supported"
        ],
        refinement=[
            dict(step_us=g["step_us"], delay=t["delay"], outcome=t["measured"]["outcome"])
            for g in refine["groups"]
            for t in g.values()
            if isinstance(t, dict) and "delay" in t
        ],
    )
