"""Change integration resolution only inside interval 333, preserving the sensor clock."""

import argparse
import secrets
from pathlib import Path
from time import monotonic_ns

from nisayon.engine.contact_rules import require, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import file_digest

from . import plan

FACTORS = (2, 4)
CASES = (0, 15, 16, 17, 18)


def manifest(bindings, run_id):
    base, frame = plan.manifest("retry", bindings, run_id)
    assignments = [dict(base["assignments"][i], subdivisions=n) for n in FACTORS for i in CASES]
    return dict(base, case="resolution", assignments=assignments), frame


def execute(request, schedule):
    from . import run

    fine = []
    n = request["subdivisions"]
    k = request["interval"]

    class Integrator:
        def mj_step(self, model, data):
            # The outer observer sets the prescribed drive before this call
            # and checks the 2 ms grid after it. No sensor is added here.
            if round(data.time * 1e9) // (plan.STEP * plan.N) != k:
                return run.mujoco.mj_step(model, data)
            original = model.opt.timestep
            require(original == plan.STEP / 1e9, "unexpected original timestep")
            try:
                model.opt.timestep = original / n
                for _ in range(n):
                    start = round(data.time * 1e9)
                    run.mujoco.mj_step(model, data)
                    force = data.qfrc_actuator[6:35]
                    require(
                        run.np.array_equal(data.actuator_force, force), "different transmission"
                    )
                    fine.append(
                        [
                            start,
                            round(data.time * 1e9),
                            model.opt.disableactuator,
                            data.ctrl.tolist(),
                            force.tolist(),
                        ]
                    )
            finally:
                model.opt.timestep = original

    class Refined(run._Observe):
        mj_step = run.native._local(run._Observe.mj_step, mujoco=Integrator())

    result = run.native._local(run.execute, _Observe=Refined)(request, schedule)
    require(len(fine) == n * plan.N, "missing fine integration")
    return dict(result, fine=fine)


def acquire(folder):
    from . import run

    def sources():
        return {**run.sources(), "resolution": file_digest(Path(__file__))}

    start = monotonic_ns()
    spec, frame = manifest(sources(), secrets.token_hex(32))
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", spec)
    for i, slot in enumerate(spec["assignments"]):
        request = plan.request(spec, i)
        _write_once(folder / f"{i:02}.start.json", request)
        try:
            data = execute(request, frame[2])
            same(sources(), spec["bindings"], "changed sources")
            _write_once(folder / f"{i:02}.result.json", data)
        except Exception as exc:
            _write_once(
                folder / f"{i:02}.failed.json",
                {"elapsed_ns": monotonic_ns() - start, "error": type(exc).__name__},
            )
            raise
        print(i, slot["subdivisions"], slot["disabled"], data["count"], flush=True)
    _write_once(folder / "cost.json", {"elapsed_ns": monotonic_ns() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    acquire(parser.parse_args().folder)
