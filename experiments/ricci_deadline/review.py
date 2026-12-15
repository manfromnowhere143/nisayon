"""Check injection placement against each distinct thread and the N122 receiver."""

import argparse
from dataclasses import asdict, replace
from pathlib import Path

from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest

from ..ricci_state.audit import audit
from ..ricci_state.report import measurements
from ..ricci_timing.audit import monotone
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import history
from ..ricci_timing.review import checked
from . import study
from .diagnose import MS, diagnose, observe


def check_sync(packet):
    driver, worker = packet["processes"]
    for pid in (driver, worker):
        integer(pid, 1, 2**31 - 1)
    require(driver != worker, "worker identity")
    sync = packet["sync"]
    require(len(sync) == 5, "clock samples missing")
    end = 0
    for before, remote, after in sync:
        monotone(end, before, remote, after)
        end = after
    monotone(end, packet["record"]["origin"])
    return [max(b - c for a, b, c in sync), min(b - a for a, b, c in sync)]


def check_spans(packet, spec):
    events = packet["record"]["events"]
    expected = set()
    if spec["trace"]:
        for tick, e in enumerate(events):
            expected.add(("driver", tick))
            if e["job"]:
                expected.update((("worker", tick), ("receiver", tick)))
    threads = {}
    for role, tick, start, end, cpu, tid in packet["spans"]:
        integer(tick, 0, len(events) - 1)
        require((role, tick) in expected, "unexpected or duplicate span")
        expected.remove((role, tick))
        integer(tid, 1, 2**64 - 1)
        same(tid, threads.setdefault(role, tid), "thread changed")
        monotone(start, end)
        integer(cpu, 0, end - start + MS)
        e = events[tick]
        slot = e["job"]
        if role == "driver":
            monotone(e["latched"], start, end, e["prepared"])
        elif role == "worker":
            monotone(slot["reply"]["entry"], start, end, slot["reply"]["returned"])
        else:
            monotone(packet["taken"][tick], start, slot["sent"], slot["ready"], end)
    require(not expected, "lost span")
    if "receiver" in threads:
        require(threads["receiver"] != threads["driver"], "missing receiver thread")
    return threads


def verify_probes(packet, spec):
    events = packet["record"]["events"]
    expected = {}
    for tick, label in spec["schedule"]:
        if tick >= len(events):
            continue
        e = events[tick]
        job = e["job"]
        if label == "driver":
            expected[tick, label] = (e["latched"], e["prepared"], 24)
        elif job:
            reply = job["reply"]
            if label == "dispatch":
                expected[tick, label] = (packet["taken"][tick], job["sent"], 24)
            if label in ("cpu", "wait", "mixed"):
                expected[tick, "cpu" if label == "cpu" else "wait"] = (
                    reply["entry"],
                    reply["returned"],
                    12 if label == "mixed" else 24,
                )
            if label in ("delivery", "mixed"):
                expected[tick, "delivery"] = (
                    reply["returned"],
                    reply["sent"],
                    12 if label == "mixed" else 24,
                )
    for tick, loc, start, end, cpu in packet["probes"]:
        integer(tick, 0, len(events) - 1)
        require((tick, loc) in expected, "incorrect injection")
        low, high, ms = expected.pop((tick, loc))
        monotone(low, start, end, high)
        integer(cpu, 0, end - start + MS)
        require((cpu if loc == "cpu" else end - start) >= ms * MS, "short disturbance")
    require(not expected, "missing injection evidence")


def observations(packet, spec):
    rec = packet["record"]
    events = rec["events"]
    rows = []
    for tick, label in spec["schedule"]:
        row = {
            "trial": spec["trial"],
            "window": int(tick >= 650),
            "trace": spec["trace"],
            "tick": tick,
            "label": label,
            "exposed": False,
            "diagnosis": "missing",
            "elapsed": "missing",
            "erased": None,
        }
        if tick < len(events):
            sample = observe(events[tick], packet["taken"][tick], rec["origin"] + tick * PERIOD)
            if label in ("sham", "driver") or events[tick]["job"] is not None:
                row.update(
                    exposed=True,
                    sample=asdict(sample),
                    diagnosis=diagnose(sample),
                    elapsed=diagnose(replace(sample, cpu=None), elapsed_only=True),
                )
                if sample.cpu is not None:
                    row["erased"] = diagnose(replace(sample, cpu=None))
        rows.append(row)
    return rows


def inspect(packet, spec, replay):
    verdict, losses = audit(packet, spec)
    offset = check_sync(packet)
    threads = check_spans(packet, spec)
    verify_probes(packet, spec)
    result = {"measured": verdict, "losses": losses}
    info, _ = measurements(packet, result)
    rec = packet["record"]
    if replay:
        from ..ricci_state.trial import controlled

        rerun, outcome, _ = controlled(spec, packet)
        same(rec["initial"], rerun["initial"], "startup changed")
        same(verdict, outcome, "task changed")
    return {
        **result,
        **info,
        "clock_offset_ns": offset,
        "threads": threads,
        "history": digest(history(rec["events"])),
    }


def records(folder, index_pin, validate, assignments):
    index = checked(folder / "index.json", pin(index_pin))
    plan = index["plan"]
    validate(plan)
    same(plan, decode_json((folder / "plan.json").read_bytes()), "changed plan")
    specs = assignments(plan)
    require(not list(folder.glob("*.failure.json")), "interrupted acquisition")
    for ext in ("start.json", "json.gz"):
        same(
            sorted(p.name for p in folder.glob("*." + ext)),
            sorted(f"{i:02}.{ext}" for i in range(len(specs))),
            "changed enrollment",
        )
    end = 0
    for i, (spec, sha) in enumerate(zip(specs, index["trials"], strict=True)):
        same(spec, decode_json((folder / f"{i:02}.start.json").read_bytes()), "wrong enrollment")
        packet = checked(folder / f"{i:02}.json.gz", pin(sha))
        monotone(end, packet["record"]["origin"])
        end = packet["record"]["events"][-1]["selected"]
        yield packet, spec


def review(folder, index_pin, replay=False):
    trials, rows = [], []

    def assignments(plan):
        return [study.treatment(plan, i) for i in range(len(study.ORDER))]

    for packet, spec in records(folder, index_pin, study.validate, assignments):
        trials.append(inspect(packet, spec, replay))
        rows.extend(observations(packet, spec))
    return {
        "index": index_pin,
        "trials": trials,
        "probes": rows,
        "decision": study.decision(rows) if replay else None,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("sha256")
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    print(canonical_bytes(review(args.folder, args.sha256, args.replay)).decode())
