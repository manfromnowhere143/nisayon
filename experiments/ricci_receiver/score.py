"""Score entire service histories, including empty ports and unmatched pairs."""

from collections import Counter
from itertools import combinations
from statistics import median

from nisayon.engine.contact_rules import require, same

from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import compare, history
from ..ricci_warning.cases import MISSES
from .protocol import BLOCKS, CONDITIONS, COUNT, ROUTES


def summarize(packet):
    spec = packet["spec"]
    events = packet["events"]
    result = packet["measured"]
    missing = [r["tick"] for r in events if r["choice"] == "none"]
    j = spec["focus"]
    focus = events[j] if j < len(events) else None
    last = 0
    longest = 0
    for r in events:
        last = 0 if r["issued"]["accept"] else last + 1
        longest = max(longest, last)

    def age(row, stamp):
        return stamp - packet["origin"] - row["tick"] * PERIOD

    def delay(row):
        return age(row, row["stored"]["backup"]["published"])

    point = None
    if focus:
        r = focus
        p = r["job"]
        point = dict(
            choice=r["choice"],
            sampled_ns=age(r, r["sampled"]),
            source_ns=age(r, r["released"]),
            driver_read_ns=age(r, r["driver"][1]),
            driver_received_ns=age(r, r["driver"][2]),
            driver_return_ns=age(r, r["returned"]),
            backup_ns=delay(r),
            worker_validation_ns=None if p is None else age(r, p["validated"]),
            worker_ready_ns=None if p is None else age(r, p["ready"]),
            worker_publication_ns=age(r, r["stored"]["worker"]["published"])
            if "worker" in r["stored"]
            else None,
            seal_ns=age(r, r["sealed"]),
            selected_ns=age(r, r["selected"]),
            latch_ns=age(r, events[j + 1]["latched"]) if j + 1 < len(events) else None,
            picked_ns=age(r, r["picked"]),
            next_start_ns=age(r, events[j + 1]["job"]["sent"])
            if j + 1 < len(events) and events[j + 1]["job"]
            else None,
        )
    complete = result["outcome"] == "supported"
    return dict(
        trial=spec["trial"],
        session=spec["session"],
        block=spec["block"],
        challenge=spec["challenge"],
        route=spec["route"],
        focus=point,
        measured=result,
        empty=missing,
        task=complete,
        joint=complete and not missing,
        vetoes={str(d["tick"]): d["reasons"] for d, _, _ in packet["jobs"] if d["reasons"]},
        late=[r["tick"] for r in events if r["job"] and age(r, r["job"]["validated"]) > PERIOD],
        unscheduled=[r["tick"] for r in events if r["taken"] is None],
        expired=[r["tick"] for r in events if r["taken"] is not None and not r["job"]],
        backup_selections=[r["tick"] for r in events if r["choice"] == "backup"],
        peak_refusals=longest,
        median_backup_ns=median([delay(r) for r in events]),
        wall_ns=packet["drained"] - packet["begin"],
        worker_thread_ns=sum(r["job"]["reply"]["cpu"] for r in events if r["job"]),
        process_cpu_ns=packet["trace"]["cost"]["cpu_ns"],
        driver_cpu_ns=packet["driver_cpu"],
        worker_cpu_ns=packet["worker_total_ns"],
    )


def paired(a, b, j):
    # a and b are histories. The already-latched input and this sample precede selection.
    changes = compare(a, b)
    later = (
        min(len(a), len(b)) > j and a[:j] == b[:j] and a[j][0] == b[j][0] and a[j][2:] == b[j][2:]
    )
    return dict(
        matched=later, first=changes, length=min(len(a), len(b)) if len(a) != len(b) else None
    )


def evaluate(packets):
    rows = []
    paths = {}
    for packet in packets:
        item = summarize(packet)
        rows.append(item)
        paths[item["trial"]] = history(packet["events"])
    same([r["trial"] for r in rows], list(range(COUNT)), "missing service")
    trials = {(r["block"], r["challenge"], r["route"]): r for r in rows}
    same(len(trials), COUNT, "duplicate treatment")
    pairs = []
    gate = True
    for b in BLOCKS:
        for c in CONDITIONS:
            group = {arm: trials[b, c, arm] for arm in ROUTES}
            for r in group.values():
                f = r["focus"]
                if not f:
                    gate = False
                    continue
                if c == "worker":
                    gate &= (f["worker_validation_ns"] or 0) >= 22_000_000
                if c == "near":
                    gate &= f["driver_read_ns"] >= 19_000_000
                if c == "source":
                    gate &= f["choice"] == "none" and f["source_ns"] >= 22_000_000
                if c == "driver":
                    if r["route"] == "direct":
                        gate &= r["joint"] and f["choice"] == "backup" and f["backup_ns"] <= PERIOD
                    else:
                        gate &= (
                            f["choice"] == "none"
                            and f["backup_ns"] >= f["driver_read_ns"] >= 22_000_000
                        )
            for original, candidate in combinations(ROUTES, 2):
                a, other = group[original], group[candidate]
                i, k = a["trial"], other["trial"]
                comparison = paired(paths[i], paths[k], MISSES[b])
                test = dict(
                    block=b,
                    challenge=c,
                    base=original,
                    alternative=candidate,
                    trials=[i, k],
                    joint=int(other["joint"]) - int(a["joint"]),
                    task=int(other["task"]) - int(a["task"]),
                    **comparison,
                )
                pairs.append(test)
                if candidate == "direct" and c == "driver":
                    gate &= comparison["matched"] and test["joint"] == 1
                if candidate == "direct" and c in ("ordinary", "worker", "near"):
                    gate &= min(test["joint"], test["task"]) >= 0

    def balance(items, metric):
        gains = [p[metric] for p in items]
        require(len(gains) == 3, "expected three blocks")
        drop = [sum(gains) - x for x in gains]
        return dict(
            wins=gains.count(1),
            losses=gains.count(-1),
            ties=gains.count(0),
            leave_one_out_net=[min(drop), max(drop)],
        )

    summaries = []
    for c in CONDITIONS:
        for base, alternative in combinations(ROUTES, 2):
            items = [
                p
                for p in pairs
                if (p["challenge"], p["base"], p["alternative"]) == (c, base, alternative)
            ]
            summaries.append(
                dict(
                    challenge=c,
                    base=base,
                    alternative=alternative,
                    matched=sum(p["matched"] for p in items),
                    joint=balance(items, "joint"),
                    task=balance(items, "task"),
                )
            )
    return dict(
        trials=rows,
        pairs=pairs,
        contrasts=summaries,
        counts=Counter(r["measured"]["outcome"] for r in rows),
        joint=sum(r["joint"] for r in rows),
        advance_if_reconstructed=gate,
        promote=False,
    )
