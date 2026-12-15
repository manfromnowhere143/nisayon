"""Evaluate the predeclared four services and the separate trace overhead pairs."""

import json
from math import ceil
from statistics import median

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import decode_json

from ..ricci_timing.review import checked
from .pins import INDEX
from .reader import differences, read
from .records import HERE


def distribution(values):
    ordered = sorted(values)
    require(ordered, "empty clock series")
    return dict(
        n=len(ordered),
        median=median(ordered),
        p99=ordered[ceil(0.99 * len(ordered)) - 1],
        maximum=ordered[-1],
    )


def summary(run):
    rows = run.rows
    jobs = [r for r in rows if r.job is not None]
    stops = [r for r in rows[1:] if r.selection == "backup"]
    return dict(
        trial=run.identity.trial,
        packet=run.identity.packet,
        outcome=run.outcome,
        ticks=len(rows),
        violations=run.violations,
        setdown_ticks=run.setdown_ticks,
        park_min_m=run.park_min_m,
        inspect_max_error_m=run.inspect_max_error_m,
        deadline_losses=[r.tick for r in jobs if r.job.disposition == "deadline"],
        vetoes={str(r.tick): r.job.vetoes for r in jobs if r.job.vetoes},
        missed_starts={str(r.tick): r.dispatch for r in rows if not r.job},
        backup_after_startup={str(r.tick): r.backup.reason for r in stops},
        unqualified_after_startup=[
            r.tick for r in rows[1:] if r.shadow_choice == "no_qualified_command"
        ],
        worker_cpu_ns=sum(r.job.cpu_ns for r in jobs),
        clocks_ns=dict(
            wake=distribution([r.woke_ns - r.target_ns for r in rows]),
            preparation=distribution([r.prepared_ns - r.latched_ns for r in rows]),
            worker=distribution([r.job.returned_ns - r.job.entry_ns for r in jobs]),
            cpu=distribution([r.job.cpu_ns for r in jobs]),
            validated=distribution([r.job.validated_ns - r.target_ns for r in jobs]),
            available=distribution([r.job.available_ns - r.target_ns for r in jobs]),
            selected=distribution([r.selected_ns - r.target_ns for r in rows]),
            latch=distribution(
                [r.next_latch_ns - r.target_ns for r in rows if r.next_latch_ns is not None]
            ),
        ),
    )


def comparison(hold, sham):
    j = 325
    delta = differences(hold, sham)
    if min(len(hold.rows), len(sham.rows)) <= j:
        return dict(pass_gate=False, differences=delta, reason="did not reach assignment")
    a, b = hold.rows[j], sham.rows[j]
    common = all(
        delta[k] is None or delta[k] > j
        for k in (
            "sensor",
            "applied",
            "drive",
            "physics",
            "estimate",
            "primal",
            "worker",
            "dispatch",
        )
    )
    loss = bool(
        a.job and a.job.accepted and a.job.disposition == "deadline" and a.selection == "backup"
    )
    timely = bool(
        b.job and b.job.accepted and b.job.disposition == "eligible" and b.selection == "proposal"
    )
    return dict(
        pass_gate=common and loss and timely and delta["selected"] == j,
        common=common,
        loss=loss,
        timely=timely,
        differences=delta,
    )


def review():
    folder = HERE / "evidence/measured"
    index = checked(folder / "index.json", INDEX)
    runs = []
    trials = []
    previous = 0
    sessions = {}
    for i, sha in enumerate(index["trials"]):
        run = read("N126", i, sensors="attested")
        runs.append(run)
        packet = checked(folder / f"{i:02}.json.gz", sha)
        spec = packet["record"]["spec"]
        sid = spec["session"]
        same(sid, i // 2, "session changed")
        same(
            sessions.setdefault(sid, packet["session_pid"]),
            packet["session_pid"],
            "changed process",
        )
        same(
            packet["preflight"],
            decode_json((folder / f"{i:02}.host.json").read_bytes()),
            "host capture",
        )
        done = decode_json((folder / f"{i:02}.done.json").read_bytes())
        same([done["sha"], done["pid"]], [sha, packet["session_pid"]], "unrelated completion")
        require(
            previous
            < done["start"]
            <= run.identity.origin_ns
            < packet["after"]["sample_ns"]
            <= done["stop"],
            "overlap",
        )
        previous = done["stop"]
        after = packet["after"]
        item = summary(run)
        item.update(
            held=bool(spec["delay"]),
            trace=spec["instrument_backup"],
            pre_idle=packet["preflight"][-1]["idle_percent"],
            post_idle=after["idle_percent"],
            host_ok=after["power"] == "Battery Power" and not after["warning"],
            worker_total_ns=packet["worker_total_ns"],
            wall_with_drain_ns=packet["record"]["total_ns"],
        )
        if item["trace"]:
            item["trace_duration_ns"] = distribution(
                [hi - lo for lo, hi in packet["backup_bounds"]]
            )
        trials.append(item)
    require(len(runs) == 8 and len(set(sessions.values())) == 4, "missing independent launches")
    pairs = []
    overhead = []
    for i in (0, 2, 4, 6):
        if i < 4:
            a, b = (i, i + 1) if trials[i]["held"] else (i + 1, i)
            pairs.append(dict(hold=a, sham=b, **comparison(runs[a], runs[b])))
        else:
            a, b = (i, i + 1) if trials[i]["trace"] else (i + 1, i)
            delta = {
                metric: {
                    q: trials[a]["clocks_ns"][metric][q] - trials[b]["clocks_ns"][metric][q]
                    for q in ("median", "p99", "maximum")
                }
                for metric in ("preparation", "validated", "available")
            }
            overhead.append(
                dict(on=a, off=b, on_minus_off_ns=delta, differences=differences(runs[a], runs[b]))
            )
    complete = all(t["outcome"] == "supported" for t in trials[:4])
    supported = (
        complete and all(t["host_ok"] for t in trials[:4]) and all(r["pass_gate"] for r in pairs)
    )
    return dict(
        index=INDEX,
        trials=trials,
        pairs=pairs,
        overhead=overhead,
        diagnostic_complete=sum(t["outcome"] == "supported" for t in trials[:4]),
        diagnostic_pass=supported,
        backup_ready_on_required_releases=supported
        and all(not t["unqualified_after_startup"] for t in trials[:4]),
        promotion=False,
    )


if __name__ == "__main__":
    print(json.dumps(review(), indent=2))
