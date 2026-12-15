"""Independent reconstruction of file order, scheduling boundaries and task outcomes."""

import argparse
import secrets
from hashlib import sha256
from pathlib import Path

from nisayon.engine.contact_rules import integer, require, same
from nisayon.engine.io import canonical_bytes, digest

from ..ricci_timing.audit import monotone
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import history
from . import archive, sharing, study
from .diagnose import MS
from .review import inspect, records


def identities():
    result = []
    for data, expected in archive.catalogue():
        same(sha256(data).hexdigest(), expected, "archive mismatch")
        result.append(expected)
    same(len(result), archive.FILES, "archive size")
    return result


def verify(packet, spec, files):
    events = packet["record"]["events"]
    origin = packet["record"]["origin"]
    entries = packet["archive"]
    monotone(packet["worker_total_ns"], packet["drained_cpu_ns"])
    integer(packet["preload_ns"], 0, origin)
    arrival = spec["arrival"]
    rule = spec["rule"]
    work = iter(entries)
    offset = 0
    slices = []
    logs = {d["tick"]: times for d, times, _ in packet["jobs"]}
    for tick, event in enumerate(events):
        slot = event["job"]
        if not slot or arrival is None or tick < arrival or offset == len(files):
            continue
        release = origin + PERIOD * tick
        prev = logs[tick]["treated"]
        first = offset
        while offset < len(files):
            entry = next(work, None)
            require(entry is not None, "missing archive work")
            t, start, end, cpu, actual = entry
            same([tick, files[offset]], [t, actual], "wrong job or digest")
            monotone(prev, start, end, slot["free"])
            integer(cpu, 0, end - start + MS)
            prev = end
            offset += 1
            if rule == "fixed" and offset - first == 8:
                break
            if rule == "budget" and end >= release + 14 * MS:
                break
        slices.append([tick, offset - first, prev - release])
    require(next(work, None) is None, "unassigned work")
    age = None
    if arrival is not None and offset == len(files):
        age = entries[-1][2] - origin - arrival * PERIOD
    ok = None if arrival is None else age is not None and age <= 320 * MS
    prefix = None
    if arrival is not None and len(events) > arrival and events[arrival]["job"]:
        prefix = digest(history(events[: arrival + 1]))
    return {
        "rule": rule,
        "arrival": arrival,
        "archive_ok": ok,
        "finish_age_ns": age,
        "files": offset,
        "slices": slices,
        "archive_cpu_ns": sum(r[3] for r in entries),
        "archive_elapsed_ns": sum(r[2] - r[1] for r in entries),
        "preload_ns": packet["preload_ns"],
        "drained_cpu_ns": packet["drained_cpu_ns"],
        "prefix": prefix,
    }


def review(folder, index_pin, replay=False):
    files = identities()
    rows = []
    for packet, spec in records(folder, index_pin, sharing.validate, sharing.assignments):
        row = inspect(packet, spec, replay)
        row.update(verify(packet, spec, files))
        row["task"] = row["measured"]["outcome"] == "supported"
        row["joint"] = row["task"] and row["archive_ok"] is not False
        rows.append(row)
    decision = None
    if replay:
        if len(rows) == 3:
            decision = {"proceed": any(r["joint"] for r in rows if r["rule"] != "batch")}
        else:
            decision = sharing.decide(rows)
    return {"index": index_pin, "trials": rows, "decision": decision}


def collect(folder, phase, seeds):
    from examples.qualification.contact_transition import native

    from .service import live

    plan = {
        "id": secrets.token_hex(32),
        "native": native.bindings(),
        "phase": phase,
        "seeds": seeds,
        "sources": sharing.sources(),
    }
    sharing.validate(plan)
    study.acquire(folder, plan, sharing.assignments(plan), live, sharing.sources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--develop", action="store_true")
    group.add_argument("--sha256")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.develop:
        collect(args.directory, "development", sharing.exposed()[:1])
    else:
        print(canonical_bytes(review(args.directory, args.sha256, args.replay)).decode())
