"""Localize the only A stop in the discretization screen. Exposed conditions only."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from inspect import getclosurevars
from pathlib import Path
from time import monotonic_ns, process_time_ns
from types import SimpleNamespace
from unittest.mock import patch

import mujoco
import numpy as np
from ricci_brain import episode as brain

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest, write_json

from ..ricci_recovery import service
from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from ..ricci_warning import runtime
from ..ricci_warning.cases import capacity, case
from .pins import SCREEN
from .records import HERE

STEPS = (2000, 1000, 500, 250)
CONDITIONS = ("timely", "loss", "immediate", "continue_timely", "continue_loss")


def simulation(spec):
    run = service.trial.simulation(spec)
    us = spec["step_us"]
    require(us in STEPS, "unsupported integration cadence")
    factor = 2000 // us

    class Refined(run.__globals__["Plant"]):
        def __init__(self, initial):
            super().__init__(initial)
            same(self.m.opt.timestep, 0.002, "wrong original integration step")
            self.m.opt.timestep = 0.002 / factor

        def advance(self, tick):
            m, d = self.m, self.d
            drive = sha256()
            self.actions.update(d.ctrl.tobytes())
            for sub in range(10):
                mujoco.mj_setState(m, self.sensor, brain.state(m, d), brain.STATE)
                mujoco.mj_forward(m, self.sensor)
                self.queue.append(
                    self.stream.capture(m, self.sensor, tick * 10 + sub, tick * 0.02 + sub * 0.002)
                )
                for _ in range(factor):
                    mujoco.mj_step(m, d)
                    drive.update(d.actuator_force.tobytes())
            require(not any(w.number for w in d.warning), "integration warning")
            state = brain.state(m, d).tobytes()
            self.whole.update(state)
            self.parts[int(tick >= 650) + int(tick >= 725)].update(state)
            self.states.append(sha256(state).hexdigest())
            self.truth.append(self.measure())
            return dict(physics=self.states[-1], drive=drive.hexdigest())

    run.__globals__["Plant"] = Refined
    return run


class Inspect(service.Engine):
    """Recheck active rows outside the controller. Return its original verdict."""

    def run(self, controller, P, q, A, lower, upper, check):
        def observe(result):
            answer = check(result)
            peak = answer[1].get("max_normalized_constraint_residual")
            if peak is not None and peak > 1:
                tol = np.asarray(getclosurevars(check).nonlocals["tolerances"])
                value = A @ result.x
                error = np.maximum(0, np.maximum(lower - value, value - upper))
                k = int(np.argmax(error / tol))
                same(float(error[k] / tol[k]), peak, "row mismatch")
                joint = None
                if k >= len(A) - 29:
                    j = k - len(A) + 29
                    v = 6 + j
                    same(A[k].tolist(), np.eye(A.shape[1])[v].tolist(), "not a braking row")
                    joint = controller.m.joint(int(controller.m.dof_jntid[v])).name
                self.log.setdefault("failed_rows", []).append(
                    dict(
                        row=k,
                        joint=joint,
                        tolerance=float(tol[k]),
                        error=float(error[k]),
                        limit="upper" if value[k] > upper[k] else "lower",
                    )
                )
            return answer

        return super().run(controller, P, q, A, lower, upper, observe)


def execute(us, name):
    arm = "B" if name.startswith("continue") else "A"
    rule = "immediate" if name == "immediate" else "original"
    spec = case(7, arm, not name.endswith("timely")) | dict(
        name=name, step_us=us, action="seat", rule=rule
    )
    trial = SimpleNamespace(Direct=service.trial.Direct, simulation=simulation)
    observed = []

    class Observer(runtime.Instrument):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            observed.append(self)

    run = runtime.local(service.controlled, trial=trial, Instrument=Observer)
    # Isolated offline subprocess. No observer or timer in the live path.
    with patch.object(service, "Engine", Inspect):
        record, score, jobs = run(spec)
    (worker,) = observed
    events = record["events"]
    h = history(events)
    result = dict(
        step_us=us,
        name=name,
        policy=arm,
        delay=spec["delay"],
        recipe=spec["recipe"],
        initial=record["trace"]["hashes"]["initial"],
        history=digest(h),
        measured=score,
        miss=worker.warning.miss,
        transfer=worker.warning.transfer,
        request=worker.request.fired,
        effective=worker.request.effective,
        exceptions={
            str(d["tick"]): dict(reasons=d["reasons"], **log)
            for d, log in jobs
            if d["reasons"] or log["route"] != "primary"
        },
        fallback=[e["tick"] for e in events if not e["issued"]["accept"]],
    )
    return result, h


def contrast(left, right, tick=None):
    change = compare(left, right)
    k = change["issued"]
    if tick is not None:
        same(k, tick, "unexpected first selection change")
    if k is None:
        same(left, right, "changed history without new command")
        return dict(change=change, prefix=digest(left))
    same(left[:k], right[:k], "different prefix")
    same(left[k][0], right[k][0], "premature sensor change")
    same(left[k][2:], right[k][2:], "premature actuation")
    if change["applied"] is not None:
        same(change["applied"], k + 1, "actuation time")
    return dict(change=change, prefix=digest(left[:k]))


def group(us):
    start = process_time_ns()
    rows, h = {}, {}
    for name in CONDITIONS:
        rows[name], h[name] = execute(us, name)
        same(rows[name]["initial"], rows["timely"]["initial"], "reset")
        same(rows[name]["recipe"], rows["timely"]["recipe"], "contact or load")
    if us >= 1000:
        folder = HERE / "evidence/screen"
        index = checked(folder / "index.json", SCREEN)
        f = f"{us // 1000}-7A-0-600.json"
        ref = checked(folder / f, index["files"][f])
        for i, name in enumerate(("timely", "loss")):
            for field in ("initial", "history", "measured", "fallback"):
                same(rows[name][field], ref[i][field], "A reconstruction mismatch")
    comparisons = dict(
        loss=contrast(h["timely"], h["loss"], 31),
        immediate=contrast(h["loss"], h["immediate"]),
        continued_loss=contrast(h["continue_timely"], h["continue_loss"], 31),
        b_timely=contrast(h["timely"], h["continue_timely"]),
        b_loss=contrast(h["loss"], h["continue_loss"]),
    )
    same(rows["immediate"]["request"], 32, "miss recognition")
    return dict(rows=rows, comparisons=comparisons), process_time_ns() - start


def run(folder):
    start = monotonic_ns()
    folder.mkdir(parents=True)
    plan = dict(
        screen=SCREEN,
        steps_us=STEPS,
        conditions=CONDITIONS,
        free=capacity(folder, 64),
        files={n: file_digest(HERE / n) for n in ("resolution.py", "FOLLOWUP.md")},
    )
    write_json(folder / "plan.json", plan)
    files = {}
    cpu = 0
    with ProcessPoolExecutor(max_workers=3) as pool:
        for us, (result, cost) in zip(STEPS, pool.map(group, STEPS), strict=True):
            path = folder / f"{us}.json"
            write_json(path, result)
            files[path.name] = file_digest(path)
            cpu += cost
            print(
                us,
                [(r["measured"]["outcome"], r["effective"]) for r in result["rows"].values()],
                flush=True,
            )
    index = folder / "index.json"
    write_json(
        index,
        dict(
            plan=file_digest(folder / "plan.json"),
            files=files,
            wall_ns=monotonic_ns() - start,
            task_cpu_ns=cpu,
        ),
    )
    print(file_digest(index))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    run(cli.parse_args().out)
