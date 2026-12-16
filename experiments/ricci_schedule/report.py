"""Recompute every measured assignment before comparing the arms."""

from collections import Counter, defaultdict

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import file_digest

from ..ricci_timing.review import checked
from .contrasts import decisions
from .host import checks
from .metrics import tails, timings
from .prior import parent, path, prefix
from .protocol import COUNT, DATA
from .reader import Reader
from .rules import compare


def panel(records):
    counts = dict(
        starts=len(records),
        outcomes=Counter(r["measured"]["outcome"] for r in records),
        trials=[r["trial"] for r in records],
        misses=sum(len(r["empty"]) for r in records),
        first_misses=[r["first_empty"] for r in records],
        longest_empty=max(r["longest_empty"] for r in records),
        longest_refusal=max(r["peak_refusals"] for r in records),
        vetoes=sum(len(r["vetoes"]) for r in records),
        late_validation=sum(len(r["late"]) for r in records),
        missed_starts=sum(len(r["unscheduled"]) + len(r["expired"]) for r in records),
        stops=sum(r["measured"]["outcome"] == "unresolved" for r in records),
        guard_ticks=sum(r["resource"]["guard_ticks"] for r in records),
        peak_rss=max(r["peak_rss"] for r in records),
        full_attempt_ns=sum(r["host"]["full_attempt_ns"] for r in records),
    )
    for k in (
        "reached",
        "valid",
        "intervals",
        "qualified",
        "task",
        "joint",
        "cpu_ns",
        "elapsed_ns",
        "driver_exchanges",
        "worker_exchanges",
        "drain_ns",
    ):
        counts[k] = sum(r[k] for r in records)
    for k in ("setup_ns", "task_ns", "park_ns", "inspect_ns"):
        counts[k] = sum(r["resource"][k] for r in records)
    counts["veto_reasons"] = Counter(
        reason for r in records for reasons in r["vetoes"].values() for reason in reasons
    )
    for key in ("choices", "workers", "thread_ns"):
        counts[key] = sum((Counter(r[key]) for r in records), Counter())
    return counts


def controls(old, new):
    """Diagnostic cross-checks only. Neither the assignments nor the gate use these links."""
    checks = []
    # The prior block 5 loss had a worker hold at 31. Trial 44 is the ordinary control.
    for prev, ids, tick in (
        (7, (8, 9, 16, 17), 489),
        (24, (10, 11, 18, 19), 197),
        (34, (20, 21), 724),
        (44, (20, 21), 724),
        (9, (14, 15, 38, 39), 31),
        (15, (24, 25), 325),
        (17, (22, 23), 325),
    ):
        for i in ids:
            checks.append(
                dict(reference="N127", a=prev, b=i, tick=tick, **prefix(old[prev], new[i], tick))
            )
    for a, b, tick in (
        (8, 16, 489),
        (9, 17, 489),
        (10, 18, 197),
        (11, 19, 197),
        (22, 25, 325),
        (23, 24, 325),
        (22, 26, 325),
        (23, 27, 325),
    ):
        checks.append(dict(reference="N128", a=a, b=b, tick=tick, **prefix(new[a], new[b], tick)))
    return checks


def assess(reader, host):
    trials = []
    paths = {}
    old = {}
    pairs = []
    interference = []
    samples = defaultdict(lambda: defaultdict(list))
    grouped = defaultdict(list)
    for i in range(0, COUNT, 2):
        packets = [reader.read(k)[0] for k in (i, i + 1)]
        records, pair = compare(*packets)
        pairs.append(pair)
        for p, r in zip(packets, records, strict=True):
            paths[r["trial"]] = path(p)
            host_check = checks(host, reader.study, p)
            if host_check["overlap"] or not r["valid"]:
                interference.append(r["trial"])
            extra, series = timings(p, r)
            r.update(**extra, host=host_check)
            name = r["phase"] + "/" + r["mode"]
            grouped[name].append(r)
            for k, v in series.items():
                samples[name][k].extend(v)
            trials.append(r)
        cross = prefix(paths[i], paths[i + 1], records[0]["focus_tick"])
        for key in ("matched", "length", "first"):
            same(pair[key], cross.pop(key), "independent prefix check")
        pair.update(cross)
    prior = parent(old)
    return dict(
        index=reader.study.index,
        prior=prior,
        diagnostic_prefixes=controls(old, paths),
        trials=trials,
        chronological_pairs=pairs,
        overall=panel(trials),
        arms={
            name: panel(rows) | dict(tails=tails(samples[name])) for name, rows in grouped.items()
        },
        runners_s=sum(s["wall_seconds"] for s in host["sessions"]),
        decision=decisions(trials, pairs, interference),
    )


def verify():
    from .pins import ASSESSMENT, POWER

    record = assess(Reader.published(), checked(DATA / "power.json", POWER))
    same(record, checked(DATA / "assessment.json", ASSESSMENT), "scheduling score changed")
    return record


def repeat(path):
    original = Reader.published().witness
    require(not path.samefile(DATA / "replay.json"), "supply a distinct reconstruction")
    replica = checked(path, file_digest(path))
    same(sorted(original), sorted(replica), "different fields")
    for k, v in replica.items():
        if k in ("wall_ns", "task_cpu_ns"):
            require(type(v) is int and v > 0, "missing replay cost")
        else:
            same(v, original[k], "replay changed " + k)
