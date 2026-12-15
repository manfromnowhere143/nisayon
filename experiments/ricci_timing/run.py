"""Acquire paced G1 histories or reproduce the reference and observed dispatch schedules."""

import argparse
import gzip
import secrets
from contextlib import nullcontext
from pathlib import Path
from time import get_clock_info, process_time_ns
from time import monotonic_ns as clock

from examples.qualification.contact_transition import native
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import canonical_bytes, digest, write_json

from .channel import connect
from .contract import (
    ASSIGNMENT,
    CASES,
    HORIZON,
    ORDER,
    PERIOD,
    backup,
    decision,
    job_key,
    request,
    sources,
    startup,
)
from .plant import Plant, check_assets
from .worker import Controller, wait_until


class Direct:
    """Rerun native computation under fixed timing or an observed schedule, never old sensors."""

    def __init__(self, events=None):
        self.engine = Controller()
        self.initial = self.engine.initial
        self.events = events
        self.occupied = False
        self.worker_cpu = 0

    def start(self, job):
        tick = job["tick"]
        if self.events is not None:
            recorded = self.events[tick]["job"]
            if recorded is None:
                return None
        elif self.occupied:
            self.occupied = False
            return None
        self.occupied = job["hold"] != "none"
        result = self.engine.solve(tick, job["observation"], job["last"], job["repeats"])
        if self.events is not None:
            for key, value in result.items():
                same(value, recorded["reply"][key], "worker reproduction")
            same(recorded["reply"]["key"], job_key(job), "job input reproduction")
            return recorded
        return {
            "reply": result,
            "validated": job["target"] + (30_000_000 if job["hold"] == "before" else PERIOD),
        }

    def select(self, slot, target):
        if slot and slot["validated"] <= target + PERIOD:
            return slot["reply"]
        return None


def execute(spec, *, paced=False, replay=None):
    require(not (paced and replay is not None), "choose acquisition or replay")
    epoch = digest(spec)
    case = spec["case"]
    begin, cpu = clock(), process_time_ns()
    check_assets()
    mode = (
        connect(epoch)
        if paced
        else nullcontext(Direct(None if replay is None else replay["events"]))
    )
    events = []
    with mode as link:
        last = link.initial
        pending = startup(last)
        repeats = 0
        plant = Plant(last)
        origin = clock() + 40_000_000 if paced else 0 if replay is None else replay["origin"]
        times = [begin, clock()]
        for tick in range(HORIZON):
            if tick in (650, 725):
                times.append(clock())
            target = origin + tick * PERIOD
            if paced:
                wait_until(target)
            woke = clock()
            plant.latch(pending)
            latched = clock()
            obs = plant.observation(tick)
            velocity = [0.0] * 29 if obs is None else list(obs["joint_velocity"])
            fallback = backup(last, velocity)
            job = request(epoch, tick, target, case, last, repeats, obs)
            prepared = clock()
            slot = None if paced and prepared > target + PERIOD else link.start(job)
            motion = plant.advance(tick)
            integrated = clock()
            if paced:
                wait_until(target + PERIOD)
            reply = link.select(slot, target)
            command = decision(reply, fallback)
            selected = clock()
            if command["accept"]:
                last, repeats = command["torque"], 0
            else:
                repeats += 1
            row = {
                "tick": tick,
                "sensor": digest(obs),
                "velocity": velocity,
                "job": slot,
                "issued": command,
                "applied": digest(pending),
                **motion,
                "woke": woke,
                "latched": latched,
                "prepared": prepared,
                "integrated": integrated,
                "selected": selected,
            }
            if replay is not None:
                for key in ("tick", "sensor", "velocity", "issued", "applied", "physics", "drive"):
                    same(row[key], replay["events"][tick][key], f"tick {tick} changed {key}")
            events.append(row)
            pending = command
            end = plant.end(repeats)
            if end:
                break
        stop = clock()
    times += [stop] * (5 - len(times))
    cost = {
        name: times[i + 1] - times[i]
        for i, name in enumerate(("setup_ns", "task_ns", "park_ns", "inspect_ns"))
    }
    cost.update(
        total_ns=stop - begin,
        cpu_ns=process_time_ns() - cpu,
        terminal_repeats=repeats,
        guard_ticks=sum(not r["issued"]["accept"] for r in events),
        host_misses=sum(
            bool(r["job"] and r["job"]["validated"] > origin + (r["tick"] + 1) * PERIOD)
            for r in events
        ),
    )
    trace = plant.trace(spec, end, cost)
    verdict = assess(trace, spec)
    if replay is not None:
        same(len(events), len(replay["events"]), "changed horizon")
        for key in ("rows", "end", "hashes", "native_task"):
            same(trace[key], replay["trace"][key], "changed trajectory")
    return {
        "spec": spec,
        "initial": link.initial,
        "origin": origin,
        "events": events,
        "trace": trace,
        "worker_cpu": link.worker_cpu,
        "total_ns": clock() - begin,
    }, verdict


def motion(result):
    return digest([r["physics"] for r in result["events"][:650]])


def check_reference(directory):
    from experiments.ricci_research.worker_review import records, review_worker

    review_worker()
    reference = records()["rows"]
    for case, (side, slots) in CASES.items():
        result, verdict = execute({**ASSIGNMENT, "case": case})
        signature = motion(result)
        summary = {
            "motion": signature,
            "verdict": verdict,
            "cost_ns": result["total_ns"],
            "trace": result["trace"],
            "states": [r["physics"] for r in result["events"]],
        }
        write_json(directory / f"{case}.json", summary)
        print(case, verdict["outcome"], verdict["ticks"], signature[:12], flush=True)
        if side != "after":
            prior = next(r for r in reference if r["reserved"] == list(slots))
            same(signature, prior["motion_sha256"], "N119 trajectory mismatch")


def run(mode, directory):
    directory.mkdir(parents=True, exist_ok=False)
    start = clock()
    plan = {
        "id": secrets.token_hex(32),
        "mode": mode,
        "clocks": {n: vars(get_clock_info(n)) for n in ("monotonic", "thread_time")},
        "sources": sources(),
        "native": native.bindings(),
        "order": ORDER if mode == "paced" else list(CASES),
    }
    write_json(directory / "plan.json", plan)
    if mode == "fixed":
        check_reference(directory)
    else:
        for i, case in enumerate(ORDER):
            spec = {**ASSIGNMENT, "case": case, "trial": i, "plan": digest(plan)}
            write_json(directory / f"{i:02}.start.json", spec)
            try:
                result, verdict = execute(spec, paced=True)
                same(sources(), plan["sources"], "changed sources")
                with (directory / f"{i:02}.json.gz").open("xb") as out:
                    out.write(gzip.compress(canonical_bytes(result), mtime=0))
            except Exception as exc:
                write_json(
                    directory / f"{i:02}.failure.json",
                    {"exception": type(exc).__name__, "elapsed": clock() - start},
                )
                raise
            print(
                i,
                case,
                verdict["outcome"],
                verdict["ticks"],
                result["trace"]["cost"]["host_misses"],
                motion(result)[:12],
                flush=True,
            )
    same(sources(), plan["sources"], "source change")
    write_json(directory / "elapsed.json", {"wall_ns": clock() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixed", "paced"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    run(args.mode, args.directory)
