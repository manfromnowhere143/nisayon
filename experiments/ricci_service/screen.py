"""One exposed contact and timing screen. Rerun every branch from reset."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import monotonic_ns, process_time_ns
from types import SimpleNamespace

import mujoco
from ricci_brain import episode as brain

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest, write_json

from ..ricci_recovery import service
from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from ..ricci_warning import compare as controls
from ..ricci_warning import pins, runtime
from ..ricci_warning.cases import DATA, MISSES, capacity, case
from .records import HERE


def simulation(spec):
    run = service.trial.simulation(spec)

    class Fine(run.__globals__["Plant"]):
        def __init__(self, initial):
            super().__init__(initial)
            same(self.m.opt.timestep, 0.002, "wrong original integration step")
            self.m.opt.timestep = 0.001

        def advance(self, tick):
            # Preserve one capture per original 2 ms, including the RNG draw count.
            m, d = self.m, self.d
            drive = sha256()
            self.actions.update(d.ctrl.tobytes())
            for sub in range(10):
                mujoco.mj_setState(m, self.sensor, brain.state(m, d), brain.STATE)
                mujoco.mj_forward(m, self.sensor)
                self.queue.append(
                    self.stream.capture(m, self.sensor, tick * 10 + sub, tick * 0.02 + sub * 0.002)
                )
                for _ in range(2):
                    mujoco.mj_step(m, d)
                    drive.update(d.actuator_force.tobytes())
            require(not any(w.number for w in d.warning), "integration warning")
            state = brain.state(m, d).tobytes()
            self.whole.update(state)
            self.parts[int(tick >= 650) + int(tick >= 725)].update(state)
            self.states.append(sha256(state).hexdigest())
            self.truth.append(self.measure())
            return dict(physics=self.states[-1], drive=drive.hexdigest())

    run.__globals__["Plant"] = Fine
    return run


def execute(spec, step, offset=None):
    workers = []

    class Observer(runtime.Instrument):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            workers.append(self)
            original = self.warning.observe

            def observe(tick, sample):
                require(not original(tick, sample), "unexpected alarm")
                t = self.warning.transfer
                if offset is not None and t is not None and tick == t + offset:
                    self.warning.fired = tick
                    return True
                return False

            self.warning.observe = observe

    trial = (
        service.trial
        if step == 2
        else SimpleNamespace(Direct=service.trial.Direct, simulation=simulation)
    )
    run = runtime.local(service.controlled, trial=trial, Instrument=Observer)
    rec, score, diagnostics = run(spec)
    (w,) = workers
    events = rec["events"]
    h = history(events)
    result = dict(
        step_ms=step,
        block=spec["block"],
        policy=spec["policy"],
        mu=spec["recipe"]["mu_milli"],
        delay=spec["delay"],
        offset=offset,
        transfer=w.warning.transfer,
        requested=w.request.fired,
        effective=w.request.effective,
        initial=rec["trace"]["hashes"]["initial"],
        history=digest(h),
        measured=score,
        vetoes={str(d["tick"]): d["reasons"] for d, _ in diagnostics if d["reasons"]},
        fallback=[e["tick"] for e in events if not e["issued"]["accept"]],
    )
    return result, h


def branch(ref, prior, spec, step, delay, offset):
    row, h = execute(spec | {"delay": delay}, step, offset)
    same(row["initial"], ref["initial"], "different starting state")
    change = compare(prior, h)
    row["change"] = change
    t = delay[0] if spec["policy"] == "A" else row["requested"]
    if t is None or t >= len(prior):
        same(h, prior, "change without intervention")
        row["exposure"] = "not_reached"
        return row
    same(h[:t], prior[:t], "different prefix")
    same(h[t][0], prior[t][0], "early observation change")
    same(h[t][2:], prior[t][2:], "instantaneous response")
    row["prefix"] = digest(prior[:t])
    row["exposure"] = "unchanged" if change["issued"] is None else "changed"
    if change["applied"] is not None:
        same(change["applied"], change["issued"] + 1, "wrong latch")
    if spec["policy"] == "A":
        same(change["issued"], None if str(t) in ref["vetoes"] else t, "unexplained reply loss")
    else:
        same(t, ref["transfer"] + offset, "future timing input")
    return row


def group(task):
    start = process_time_ns()
    step, name, mu = task
    block, policy = int(name[0]), name[1]
    spec = case(block, policy, name.endswith("-1")) | dict(
        name=name, action="seat", rule="original"
    )
    spec["recipe"] = spec["recipe"] | dict(mu_milli=mu)
    ref, h = execute(spec, step)
    rows = [ref]
    t = ref["transfer"]
    if policy == "A":
        grid = [MISSES[block]] + ([] if t is None else [t - 1, t])
        for tick in grid:
            rows.append(branch(ref, h, spec, step, [tick], None))
    else:
        for offset in (0, 1):
            rows.append(branch(ref, h, spec, step, spec["delay"], offset))
    if step == 2 and mu == 600:
        old = checked(DATA / "trace/index.json", pins.TRACE)["trials"]
        grid = controls.windows() if policy == "D" else {}
        for row in rows:
            key = f"{block}{policy}-{int(bool(row['delay']))}"
            if row["offset"] is not None:
                original = grid[key, row["requested"], "seat"]
            elif not row["delay"] or row["delay"] == [MISSES[block]]:
                original = next(v for v in old if v["name"] == key)
            else:
                continue
            for field in ("history", "measured"):
                same(row[field], original[field], "different N125 control or intervention")
    return rows, process_time_ns() - start


def run(folder):
    start = monotonic_ns()
    folder.mkdir(parents=True)
    tasks = [
        (step, name, mu)
        for step in [2, 1]
        for name, mu in [(f"{b}A-0", m) for b in MISSES for m in (600, 650)]
        + [(n, 600) for n in controls.LOSSES]
    ]
    files = ("screen.py", "SCREEN.md", "evidence/diagnostic.json", "evidence/measured/index.json")
    plan = dict(
        tasks=tasks,
        trace=pins.TRACE,
        windows=pins.WINDOWS,
        free=capacity(folder, 96),
        files={n: file_digest(HERE / n) for n in files},
    )
    write_json(folder / "plan.json", plan)
    history_by_group = {}
    cpu = 0
    with ProcessPoolExecutor(max_workers=3) as pool:
        for task, (rows, cost) in zip(tasks, pool.map(group, tasks), strict=True):
            path = folder / ("-".join(map(str, task)) + ".json")
            write_json(path, rows)
            history_by_group[path.name] = file_digest(path)
            cpu += cost
            print(*task, [(r["transfer"], r["measured"]["outcome"]) for r in rows], flush=True)
    path = folder / "index.json"
    write_json(
        path,
        dict(
            plan=file_digest(folder / "plan.json"),
            files=history_by_group,
            wall_ns=monotonic_ns() - start,
            task_cpu_ns=cpu,
        ),
    )
    print(file_digest(path))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
