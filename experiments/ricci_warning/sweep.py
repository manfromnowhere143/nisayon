"""Fixed-calendar intervention map. No recorded future sensor enters an execution."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from time import monotonic_ns, process_time_ns
from types import FunctionType

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest, write_json

from ..ricci_recovery import service
from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from .actions import ACTIONS, Request
from .cases import DATA, HERE, MISSES, capacity, case

TRACE = "73501fd62fcd1f73ff6fefc07fbbf81f339669fa307c54b486ab77ee7b438b1a"
LOSSES = {"2D-1": (382, 384), "5D-1": (366, 368), "7D-1": (382, 385), "7D-0": (382, 385)}


def spec(name):
    return case(int(name[0]), name[1], bool(int(name[3])))


def grid():
    for name, (transfer, lost) in LOSSES.items():
        times = [MISSES[int(name[0])] + 1, transfer, transfer + 1] + [
            lost + i for i in (0, 1, 5, 15, 30, 50, 65, 80)
        ]
        for tick in times:
            for action in ACTIONS:
                yield name, tick, action
    for block, tick in MISSES.items():
        for action in ACTIONS:
            yield f"{block}A-1", tick + 1, action


@lru_cache(maxsize=24)
def baseline(name):
    index = checked(DATA / "trace/index.json", TRACE)
    entry = next(r for r in index["trials"] if r["name"] == name)
    record, score, _ = service.controlled(spec(name))
    h = history(record["events"])
    same(entry["history"], digest(h), "control history changed")
    same(entry["measured"], score, "control score changed")
    return h


def execute(name, tick, action):
    h = baseline(name)
    requests = []

    class Scheduled(service.Instrument):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.request = Request(self.solver, action)
            requests.append(self.request)

        def compute(self, job):
            self.request.begin(job["tick"])
            if job["tick"] == tick:
                self.request.issue()
            return super().compute(job)

    base = service.controlled
    run = FunctionType(base.__code__, {**base.__globals__, "Instrument": Scheduled})
    record, score, jobs = run(spec(name))
    (request,) = requests
    same(request.fired, tick, "did not reach requested time")
    new = history(record["events"])
    same(new[:tick], h[:tick], "early physical change")
    same(new[tick][0], h[tick][0], "early input change")
    same(new[tick][2:], h[tick][2:], "instantaneous response")
    diff = compare(h, new)
    if diff["issued"] is not None:
        require(
            request.effective is not None and diff["issued"] >= request.effective,
            "unexplained command change",
        )
        if diff["applied"] is not None:
            same(diff["applied"], diff["issued"] + 1, "wrong command delay")
    return dict(
        name=name,
        action=action,
        tick=tick,
        effective=request.effective,
        prefix=digest(h[:tick]),
        history=digest(new),
        change=diff,
        measured=score,
        vetoes=[d["tick"] for d, _ in jobs if d["reasons"]],
        fallback=[e["tick"] for e in record["events"] if not e["issued"]["accept"]],
    )


def trial(task):
    folder, i, args = task
    start, cpu = monotonic_ns(), process_time_ns()
    result = execute(*args)
    path = folder / f"{i:03}.json"
    write_json(
        path, dict(result=result, wall_ns=monotonic_ns() - start, cpu_ns=process_time_ns() - cpu)
    )
    print(
        i,
        *args,
        result["effective"],
        result["measured"]["outcome"],
        result["measured"]["ticks"],
        flush=True,
    )
    return file_digest(path)


def run(folder):
    start = monotonic_ns()
    tasks = list(grid())
    require(len(set(tasks)) == len(tasks) == 141, "grid changed")
    plan = dict(
        free=capacity(HERE, 96),
        trace=TRACE,
        tasks=tasks,
        sources={n: file_digest(HERE / n) for n in ("actions.py", "sweep.py", "WINDOWS.md")},
    )
    write_json(folder / "plan.json", plan)
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(trial, ((folder, i, t) for i, t in enumerate(tasks))))
    write_json(
        folder / "index.json",
        dict(
            plan=file_digest(folder / "plan.json"),
            trials=results,
            elapsed_ns=monotonic_ns() - start,
        ),
    )
    print(file_digest(folder / "index.json"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
