"""Account for dependent intervals. Keep late setup, misses and censored recoveries."""

from collections import Counter, defaultdict

from nisayon.engine.contact_rules import require

from ..ricci_receiver.reader import first_late, worker_status
from ..ricci_timing.contract import PERIOD
from .events import crossing, decompose, rows, suspend
from .rules import HARD, groups

WIDE = 50_000


def tails(series):
    def stats(seq):
        a = sorted(seq)
        n = len(a)
        rank = {
            k: a[(n * q - 1) // 1000]
            for k, q in (("p50", 500), ("p95", 950), ("p99", 990), ("p999", 999))
        }
        return dict(n=n, **rank, max=a[-1])

    return {k: stats(v) for k, v in series.items() if v}


def assignment(spec, tick):
    if spec["challenge"] == "ordinary":
        return "ordinary"
    d = tick - spec["focus"]
    if d < 0:
        return "before_focus"
    if not d:
        return "focus"
    if d == 1 and spec["challenge"] in HARD:
        return "following_hold"
    return "suffix"


def past_edge(row, detail, deadline):
    """First recorded boundary past the next deadline. These are markers, not causes."""
    if detail:
        for key in ("begin", "capture", "ready", "queued", "done"):
            if detail[key][3] > deadline:
                return key
    if row["integrated"] > deadline:
        return "integration_end"
    if detail:
        if detail["enter"][3] > deadline:
            return "edge_enter"
        for k, (a, b) in enumerate(detail["stages"]):
            for mark in (a, b):
                if mark[3] > deadline:
                    return str(k) + "_" + mark[1]
        for key in ("returned", "request", "acquired"):
            if detail[key][3] > deadline:
                return key
    if row["sealed"] > deadline:
        return "sealed"
    if row["selected"] > deadline:
        return "selected"
    return "later"


def window(p, j, details):
    """Follow one command into the next cycle, all stamps relative to its release."""
    events = p["events"]
    r = events[j]
    target = p["origin"] + j * PERIOD
    edge = target + PERIOD
    detail = details[j]
    span = decompose(r, edge)
    point = dict(
        tick=j,
        assignment=assignment(p["spec"], j),
        integrated=r["integrated"] - target,
        sealed=r["sealed"] - target,
        selected=r["selected"] - target,
        choice=r["choice"],
        publishers={k: v["published"] - target for k, v in r["stored"].items()},
        **span,
    )
    if detail:
        subset = {
            k: detail[k][3] - target
            for k in (
                "begin",
                "capture",
                "ready",
                "queued",
                "done",
                "enter",
                "returned",
                "request",
                "acquired",
            )
        }
        h = detail["hold"]
        point.update(
            **subset,
            hold=[t - target for t in h] if h else None,
            stages=[[a[1], a[3] - target, b[3] - target, b[5] - a[5]] for a, b in detail["stages"]],
            edge_cpu=detail["acquired"][5] - detail["enter"][5],
        )
    if j + 1 < len(events):
        n = events[j + 1]
        point.update(
            next_latch=n["latched"] - target,
            next_sample=n["sampled"] - target,
            next_released=n["released"] - target,
            next_publication=n["stored"]["backup"]["published"] - target,
            next_choice=n["choice"],
        )
    return point


def runs(p, indices, details):
    events = p["events"]
    results = []
    for group in groups(indices):
        start, end = group[0], group[-1]
        deadline = p["origin"] + (start + 1) * PERIOD
        item = dict(
            start=start,
            length=len(group),
            assignment=assignment(p["spec"], start),
            first_late=first_late(p, start),
            resumed_after_deadline_ns=None,
        )
        if start:
            prev = events[start - 1]
            item.update(
                crossing=crossing(prev, deadline),
                boundary=past_edge(prev, details[start - 1], deadline),
                previous=window(p, start - 1, details),
            )
        if end + 1 < len(events):
            r = events[end + 1]
            item["resumed_after_deadline_ns"] = r["stored"][r["choice"]]["published"] - deadline
        results.append(item)
    return results


def probes(p, series):
    if "observer" not in p:
        return None
    clock = p["measurement"]["start"]
    flags = []
    lanes = {}
    for role, lane in p["observer"]["lanes"].items():
        lanes[role] = [len(lane["events"]), lane["dropped"]]
        for e in lane["events"]:
            skew = e[4] - e[3]
            series["read_span"].append(skew)
            low, high = suspend(clock["stamp"], e[3:], clock["ratio"])
            if skew > WIDE or low < -1_000_000 or high > 1_000_000:
                flags.append([role, e[0], e[1], skew, low, high])
    return dict(lanes=lanes, ambiguous=flags)


def timings(p, summary):
    series = defaultdict(list)
    details = rows(p)
    events = p["events"]
    trace = probes(p, series)
    workers = Counter()
    for j, (r, d) in enumerate(zip(events, details, strict=True)):
        target = p["origin"] + j * PERIOD
        edge = target + PERIOD
        workers[worker_status(r, edge)] += 1
        for k, dt in decompose(r, edge).items():
            series[k].append(dt)
        for key in ("woke", "latched", "sampled", "released", "integrated"):
            series[key].append(r[key] - target)
        for key, s in r["stored"].items():
            series[key + "_publication"].append(s["published"] - target)
        series["delivery_to_source"].append(r["released"] - r["sampled"])
        series["driver_round_trip"].append(r["returned"] - r["sending"])
        series["driver_validation"].append(r["verified"] - r["returned"])
        series["backup_calculation"].append(r["local"][1] - r["local"][0])
        if r["choice"] == "none":
            series["empty_wait"].append(r["selected"] - r["picked"])
        if j + 1 < len(events):
            series["next_latch_lag"].append(events[j + 1]["latched"] - edge)
        if slot := r["job"]:
            msg = slot["reply"]
            for key, span in dict(
                worker_outbound=msg["entry"] - slot["sent"],
                controller=msg["returned"] - msg["entry"],
                worker_hold=msg["sent"] - msg["returned"],
                worker_inbound=slot["received"] - msg["sent"],
                validation=slot["validated"] - slot["received"],
                feedback=slot["ack"] - slot["validated"],
                release_worker=slot["free"] - slot["ack"],
                ack_return=slot["ready"] - slot["free"],
                available=slot["ready"] - target,
            ).items():
                series[key].append(span)
        if d:
            series["capture_start"].append(d["capture"][3] - target)
            series["sample_queued"].append(d["queued"][3] - target)
            if j + 1 < len(events):
                series["queue_to_retrieval"].append(details[j + 1]["delivery"][3] - d["queued"][3])

            def interval(name, a, b):
                series[name].append(b[3] - a[3])
                series[name + "_cpu"].append(b[5] - a[5])

            interval("plant", d["begin"], d["done"])
            interval("wait", d["enter"], d["returned"])
            interval("return_to_request", d["returned"], d["request"])
            interval("acquisition", d["request"], d["acquired"])
            series["return_lag"].append(d["returned"][3] - max(edge, r["integrated"]))
            series["return_to_seal"].append(r["sealed"] - d["returned"][3])
            for prefix in ("release_", ""):
                for k, (a, b) in enumerate(d[prefix + "stages"]):
                    name = "sleep" + str(k + 1) if a[1] == "sleep_in" else "final"
                    interval(prefix + name, a, b)
            if h := d["hold"]:
                series["forced_hold"].append(h[1] - h[0])

    j = summary["focus_tick"]
    empty = runs(p, summary["empty"], details)
    for r in empty:
        if r["resumed_after_deadline_ns"] is not None:
            series["requalified_after_miss"].append(r["resumed_after_deadline_ns"])
    require(all(min(v) >= 0 for v in series.values()), "negative duration")
    peak = max(range(len(events)), key=series["excess"].__getitem__)
    refusals = groups([e["tick"] for e in events if not e["issued"]["accept"]])
    extra = dict(
        probes=trace,
        choices=Counter(r["choice"] for r in events),
        workers=workers,
        first_empty=summary["empty"][0] if empty else None,
        losses=empty,
        longest_empty=max((r["length"] for r in empty), default=0),
        veto_runs=groups([int(k) for k in summary["vetoes"]]),
        refusals=refusals,
        peak_excess=window(p, peak, details),
        focus_window=window(p, j, details) if j < len(events) else None,
        resource=p["trace"]["cost"],
        end=p["trace"]["end"],
        drain_ns=p["drained"] - p["stop"],
        driver_exchanges=p["driver_count"],
        worker_exchanges=len(p["jobs"]),
        thread_ns={
            key: sum(r[key] for r in events)
            for key in ("source_cpu", "transport_cpu", "driver_cpu")
        },
        tails=tails(series),
    )
    return extra, series
