"""Recreate the original receiver and active solver. All trace taps are read-only."""

import argparse
import gzip
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic_ns, process_time_ns
from types import FunctionType, SimpleNamespace

import numpy as np

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from ..ricci_recovery import service
from ..ricci_timing.loss import compare, history
from .cases import HERE, MISSES, capacity, case, crosscheck


def local_wrench(points, forces, origin, rotation):
    """World point forces to force and moment in the ankle's local axes."""
    f = forces @ rotation
    r = (points - origin) @ rotation
    return np.r_[f.sum(axis=0), np.cross(r, f).sum(axis=0)].tolist()


def predict(controller):
    d = controller.d
    points = controller.last_solution[-24:].reshape(2, 4, 3)
    out = []
    for side, force in zip(("left", "right"), points, strict=True):
        body = d.body(side + "_ankle_roll_link")
        xyz = np.stack([d.site(f"{side}_contact_{i}").xpos for i in range(4)])
        out.append(local_wrench(xyz, force, body.xpos, body.xmat.reshape(3, 3)))
    return out


def align(rows):
    for j, r in enumerate(rows):
        obs = r["sensor"]
        r["compares_to"] = None
        if obs is None:
            continue
        require(obs["delivered_s"] <= 0.02 * j + 1e-9, "future observation")
        k = obs["tick"] // 10 - 1
        if k < 0 or not obs["valid"][2]:
            continue
        src = rows[k]
        require(
            k + 2 == j and abs(obs["acquired_s"] - (k + 1) * 0.02 - 0.016) < 1e-9,
            "changed sensor phase",
        )
        if src["prediction"] is None or not src["selected"]["accept"]:
            continue
        if src["proposal"] != src["selected"]["torque"]:
            continue
        same(rows[k + 1]["applied"], digest(src["selected"]), "wrong applied torque")
        r["compares_to"] = k


def capture(spec):
    rows, efforts = [], []

    class Observe(service.Instrument):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            solve = self.solver.solve

            def record(*args, **kw):
                torque, meta = solve(*args, **kw)
                self.raw = torque.tolist()
                return torque, meta

            self.solver.solve = record

        def compute(self, job):
            self.raw = None
            reply = super().compute(job)
            m = self.meta
            obs = job["observation"]
            ctrl = m["controller"]
            rows.append(
                dict(
                    tick=job["tick"],
                    proposal=self.raw,
                    offered=reply["torque"],
                    reasons=m["guard"]["reasons"],
                    estimate=m["estimate"],
                    belief=m["belief"],
                    action=m["action"],
                    since=m["decision_time_s"],
                    stance=ctrl.get("stance"),
                    sensor=None
                    if obs is None
                    else {
                        k: obs[k]
                        for k in (
                            "tick",
                            "acquired_s",
                            "delivered_s",
                            "valid",
                            "foot_wrench",
                            "gyro",
                        )
                    },
                    prediction=predict(self.solver) if ctrl["ok"] else None,
                )
            )
            return reply

    def sim(spec):
        run = service.trial.simulation(spec)

        class Plant(run.__globals__["Plant"]):
            def advance(self, tick):
                result = super().advance(tick)
                efforts.append(self.d.actuator_force.tolist())
                return result

        run.__globals__["Plant"] = Plant
        return run

    base = service.controlled
    local = SimpleNamespace(simulation=sim, Direct=service.trial.Direct)
    run = FunctionType(base.__code__, {**base.__globals__, "Instrument": Observe, "trial": local})
    rec, score, _ = run(spec)
    h = history(rec["events"])
    for r, e, effort in zip(rows, rec["events"], efforts, strict=True):
        r.update(
            selected=e["issued"],
            applied=e["applied"],
            drive=e["drive"],
            last_effort=effort,
            age_ns=e["job"]["validated"] - e["tick"] * service.PERIOD,
        )
    align(rows)
    result = dict(
        block=spec["block"],
        policy=spec["policy"],
        delay=spec["delay"],
        history=digest(h),
        measured=score,
    )
    return result, h, dict(rows=rows, physical=rec["trace"]["rows"], initial=rec["initial"])


def pair(args):
    block, arm, folder = args
    miss = MISSES[block]
    entries = []
    for late in (False, True):
        name = f"{block}{arm}-{int(late)}"
        free = capacity(folder, 160)
        start, cpu = monotonic_ns(), process_time_ns()
        result, h, raw = capture(case(block, arm, late))
        crosscheck(block, arm, late, result)
        if not late:
            ref = h
        else:
            same(h[:miss], ref[:miss], "different prefix")
            same(h[miss][0], ref[miss][0], "different input")
            same(h[miss][2:], ref[miss][2:], "instantaneous effect")
            result["change"] = compare(ref, h)
            same(
                result["change"],
                dict(
                    issued=miss, applied=miss + 1, drive=miss + 1, physics=miss + 1, sensor=miss + 2
                ),
                "wrong response",
            )
        data = gzip.compress(canonical_bytes(raw), compresslevel=3, mtime=0)
        path = folder / (name + ".json.gz")
        with path.open("xb") as f:
            f.write(data)
        entry = dict(
            result,
            name=name,
            sha=file_digest(path),
            size=len(data),
            free=free,
            wall_ns=monotonic_ns() - start,
            cpu_ns=process_time_ns() - cpu,
        )
        write_json(folder / (name + ".json"), entry)
        entries.append(entry)
        print(
            name, result["measured"]["outcome"], result["measured"]["ticks"], len(data), flush=True
        )
    return entries


def collect(folder):
    free = capacity(HERE, 314)
    start = monotonic_ns()
    plan = [(b, a, folder) for a in "DABC" for b in MISSES]
    files = ["cases.py", "trace.py", "TRACE.md"]
    write_json(
        folder / "plan.json",
        dict(
            free=free,
            order=[(b, a) for b, a, _ in plan],
            sources={n: file_digest(HERE / n) for n in files},
        ),
    )
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = [e for pair_rows in pool.map(pair, plan) for e in pair_rows]
    write_json(
        folder / "index.json",
        dict(
            plan=file_digest(folder / "plan.json"), elapsed_ns=monotonic_ns() - start, trials=rows
        ),
    )
    print(file_digest(folder / "index.json"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    collect(cli.parse_args().out)
