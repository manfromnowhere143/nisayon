"""Observe MuJoCo generalized actuation at every step of a new G1 integration."""

import argparse
import hashlib
import secrets
import struct
from pathlib import Path
from time import monotonic_ns

import mujoco
import numpy as np

from examples.qualification.actuator_receipt import schedule_review, workload
from examples.qualification.command_delivery import native
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import file_digest

from . import plan
from .plan import STEP, N


def sources():
    return {
        **native.bindings(),
        "driver": file_digest(Path(__file__)),
        "assignment": file_digest(Path(plan.__file__)),
        "worker": file_digest(Path(workload.__file__)),
        "service": file_digest(Path(schedule_review.__file__)),
    }


class _Observe:
    """A private port for the simulator call, outside the controller."""

    def __init__(self, request):
        self.interval = request["interval"]
        self.off = set(request["disabled"])
        self.count = 0
        self.series = hashlib.sha256()
        self.runs = []
        self.window = []
        self.previous = None

    def __getattr__(self, name):
        return getattr(mujoco, name)

    def _identify(self, model):
        joints = model.actuator_trnid[:, 0]
        self.dofs = model.jnt_dofadr[joints]
        require(
            model.nu == 29
            and model.na == 0
            and model.opt.timestep == STEP / 1e9
            and model.opt.integrator == mujoco.mjtIntegrator.mjINT_IMPLICITFAST
            and np.all(model.actuator_group == 0)
            and np.all(model.actuator_trntype == 0)
            and np.all(model.actuator_gear[:, 0] == 1)
            and np.all(model.actuator_gear[:, 1:] == 0)
            and np.all(model.actuator_gaintype == 0)
            and np.all(model.actuator_gainprm[:, 0] == 1)
            and np.all(model.actuator_biastype == 0)
            and not np.any(model.jnt_actfrclimited)
            and np.array_equal(self.dofs, np.arange(6, 35)),
            "unqualified actuator map",
        )

    def mj_step(self, model, data):
        if not self.count:
            self._identify(model)
        tick, sub = divmod(self.count, N)
        start = round(data.time * 1e9)
        require(start == self.count * STEP and model.opt.disableactuator == 0, "off-grid input")
        group = int(tick == self.interval and sub in self.off)
        model.opt.disableactuator = group
        try:
            mujoco.mj_step(model, data)
            # For this stateless, one-to-one model the two force arrays
            # must agree. The second is the actual generalized contribution.
            current = data.qfrc_actuator[self.dofs]
            require(np.array_equal(data.actuator_force, current), "different joint transmission")
            values = current.astype("<f8", copy=False).tobytes()
            if values != self.previous:
                self.runs.append([self.count, current.tolist()])
                self.previous = values
            stop = round(data.time * 1e9)
            require(stop == start + STEP, "unexpected simulator reset or duration")
            self.series.update(struct.pack("<qqB", start, stop, model.opt.disableactuator))
            self.series.update(data.ctrl.astype("<f8", copy=False).tobytes())
            self.series.update(values)
            if tick == self.interval:
                self.window.append(
                    [start, stop, model.opt.disableactuator, data.ctrl.tolist(), current.tolist()]
                )
            self.count += 1
        finally:
            model.opt.disableactuator = 0


def execute(request, trace):
    observer = _Observe(request)

    class World:
        acquire = staticmethod(native._local(native.native.acquire, mujoco=observer))
        _policy = staticmethod(native.native._policy)
        _hash = staticmethod(native.native._hash)

    class Fixed(native._TimedPolicy):
        def __init__(self, policy, spec):
            super().__init__(policy, spec)
            self.clock = workload._Schedule(trace, spec["gate"])

        def step(self, packet, tick, now, *, modeled_elapsed_s):
            result = super().step(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
            self.events[-1]["duration_ns"] = self.clock.service
            return result

    trial = native._local(native.acquire, _TimedPolicy=Fixed, native=World)(request)
    require(observer.count == N * len(trial["events"]), "missing plant steps")
    return {
        "trial": trial,
        "count": observer.count,
        "series": observer.series.hexdigest(),
        "dofs": observer.dofs.tolist(),
        "runs": observer.runs,
        "window": observer.window,
    }


def run(case, folder):
    start = monotonic_ns()
    spec, frame = plan.manifest(case, sources(), secrets.token_hex(32))
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", spec)
    for i in range(len(spec["assignments"])):
        request = plan.request(spec, i)
        _write_once(folder / f"{i:02}.start.json", request)
        try:
            data = execute(request, frame[2])
            task = assess(data["trial"]["trace"], request)
            same(sources(), spec["bindings"], "changed sources")
            _write_once(folder / f"{i:02}.result.json", data)
        except Exception as exc:
            _write_once(
                folder / f"{i:02}.failed.json",
                {"elapsed_ns": monotonic_ns() - start, "error": type(exc).__name__},
            )
            raise
        print(case, i, request["disabled"], task["outcome"], task["ticks"], flush=True)
    _write_once(folder / "cost.json", {"elapsed_ns": monotonic_ns() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=plan.CASES)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    run(args.case, args.folder)
