"""Acquire the second observation through the G1 dynamics balance."""

import argparse
import secrets
from pathlib import Path
from time import monotonic_ns

from examples.qualification.g1_latch import run as previous
from nisayon.engine.contact_rules import require, same
from nisayon.engine.declarations import _write_once
from nisayon.engine.io import file_digest

from . import plan


def sources():
    return {
        **previous.sources(),
        "observer": file_digest(Path(__file__)),
        "loss_plan": file_digest(Path(plan.__file__)),
    }


def capture_terms(model, data):
    # Only dynamics terms. No actuator, command, group status or assignment.
    mass = previous.np.empty((model.nv, model.nv))
    previous.mujoco.mj_fullM(model, mass, data.qM)
    j = plan.DOF
    return {
        "time_ns": round(data.time * 1e9),
        "mass_row": mass[j].tolist(),
        "acceleration": data.qacc.tolist(),
        "bias": float(data.qfrc_bias[j]),
        "passive": float(data.qfrc_passive[j]),
        "constraint": float(data.qfrc_constraint[j]),
        "external_max": float(max(abs(data.qfrc_applied).max(), abs(data.xfrc_applied).max())),
    }


def execute(request, schedule):
    terms = []

    class Observed(previous._Observe):
        def mj_step(self, model, data):
            tick, sub = divmod(self.count, 10)
            if tick != plan.INTERVAL:
                return super().mj_step(model, data)
            require(previous.np.all(model.actuator_gainprm[:, 0] == 1), "unexpected gain")
            loss = request["loss_ppm"] if sub in request["affected"] else 0
            # For a full outage, use the original runtime group switch.
            if 0 < loss < plan.PPM:
                model.actuator_gainprm[:, 0] = 1 - loss / plan.PPM
            try:
                super().mj_step(model, data)
                terms.append(capture_terms(model, data))
            finally:
                model.actuator_gainprm[:, 0] = 1

    result = previous.native._local(previous.execute, _Observe=Observed)(request, schedule)
    require(len(terms) == 10, "incomplete observer")
    return dict(result, balance=terms)


def acquire(folder):
    started = monotonic_ns()
    spec, frame = plan.manifest(sources(), secrets.token_hex(32))
    folder.mkdir(parents=True, exist_ok=False)
    _write_once(folder / "plan.json", spec)
    for i, slot in enumerate(spec["assignments"]):
        request = plan.previous.request(spec, i)
        _write_once(folder / f"{i:02}.start.json", request)
        try:
            data = execute(request, frame[2])
            same(sources(), spec["bindings"], "source changed")
            _write_once(folder / f"{i:02}.result.json", data)
        except Exception as exc:
            _write_once(
                folder / f"{i:02}.failed.json",
                {"elapsed_ns": monotonic_ns() - started, "error": type(exc).__name__},
            )
            raise
        print(i, slot["profile"], data["count"], flush=True)
    _write_once(folder / "cost.json", {"elapsed_ns": monotonic_ns() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    acquire(parser.parse_args().folder)
