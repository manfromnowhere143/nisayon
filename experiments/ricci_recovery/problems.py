"""Recover the original objectives and solver state from the six N123 rejections."""

import gzip
import sys
from pathlib import Path

import numpy as np
import osqp

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest

from ..ricci_deadline import check, constraints
from ..ricci_state import trial, worker
from ..ricci_timing.review import checked

HERE = Path(__file__).parent
CONTINUE = {"eps_rel": 1e-6, "max_iter": 300}
SETTINGS = "eps_abs eps_rel max_iter scaling scaled_termination check_termination polishing polish_refine_iter delta rho adaptive_rho adaptive_rho_interval sigma alpha warm_starting time_limit".split()


def diagnostics(result, solver, P, q, A):
    s = solver.settings
    info = result.info
    require(not s.scaled_termination, "expected original unit stopping")
    x, y = result.x, result.y
    ax = float(np.linalg.norm(A @ x, np.inf))
    dual = max(float(np.linalg.norm(v, np.inf)) for v in (P @ x, A.T @ y, q))
    # z is private. ||Ax-z|| bounds the difference of the two norms.
    return {
        "settings": {k: getattr(s, k) for k in SETTINGS},
        "info": {
            k: getattr(info, k)
            for k in "status status_val status_polish prim_res dual_res obj_val iter rho_updates rho_estimate".split()
        },
        "max_ax": ax,
        "primal_threshold_bounds": [s.eps_abs + s.eps_rel * r for r in (ax, ax + info.prim_res)],
        "dual_threshold": s.eps_abs + s.eps_rel * dual,
        "relaxed_factor": 10 if info.status_val == 2 else 1,
        "stationarity": float(np.linalg.norm(P @ x + q + A.T @ y, np.inf)),
        "objective": float(0.5 * x @ P @ x + q @ x),
        "x": x.tolist(),
        "y": y.tolist(),
    }


def extract(packet, ticks, previous):
    tick = code = None
    captured = {}

    def profile(frame, event, result):
        nonlocal tick, code
        if frame.f_code is worker.Instrument.compute.__code__:
            if event == "call":
                tick = frame.f_locals["job"]["tick"]
                code = frame.f_locals["self"].solver.solve.__code__
            elif event == "return":
                tick = None
        if event != "return" or frame.f_code is not code or tick not in ticks or result is None:
            return
        f = frame.f_locals
        constraints.verify_ankle(f)
        key = previous["trial"][str(packet["record"]["spec"]["trial"])][str(tick)]
        problem = previous["problems"][key]["rows"]
        A, P, b = f["all_constraints"], f["P"], f["b"]
        same(A.tolist(), problem["matrix"], "different rows")
        same([None if np.isneginf(x) else float(x) for x in f["lower"]], problem["lower"], "low")
        same(f["upper"].tolist(), problem["upper"], "upper")
        same(f["tolerances"], problem["tolerance"], "wrong tolerances")
        same(f["result"].x.tolist(), problem["candidate"], "wrong proposal")
        warm = f["self"].last_solution
        before = next(d["before"] for d, _, _ in packet["jobs"] if d["tick"] == tick)
        same(worker.vector_pin(warm), before, "wrong warm start")
        captured[tick] = {
            "rows": problem,
            "P": P.tolist(),
            "q": b.tolist(),
            "warm": None if warm is None else warm.tolist(),
            "osqp": diagnostics(f["result"], f["solver"], P, b, A),
        }

    require(sys.getprofile() is None, "profiler already active")
    try:
        sys.setprofile(profile)
        trial.controlled(packet["record"]["spec"], packet)
    finally:
        sys.setprofile(None)
    same(list(captured), ticks, "missing capture")
    return captured


def collect():
    index = checked(check.BASE / "confirmation/index.json", check.FRESH_INDEX)
    previous = checked(check.BASE / "constraints.json.gz", check.CONSTRAINTS)
    systems = {}
    for i, ticks in constraints.STOPS.items():
        packet = checked(check.BASE / f"confirmation/{i:02}.json.gz", index["trials"][i])
        for tick, p in extract(packet, ticks, previous).items():
            key = digest(p["rows"])
            item = systems.setdefault(key, {"problem": p, "jobs": []})
            same(item["problem"], p, "different objective or solver state")
            item["jobs"].append([i, tick])
    require(len(systems) == 6, "wrong number of problems")
    return systems


def arrays(p):
    from scipy.sparse import csc_matrix

    r = p["rows"]
    return dict(
        P=csc_matrix(p["P"]),
        q=np.array(p["q"]),
        A=csc_matrix(r["matrix"]),
        l=np.array([-np.inf if x is None else x for x in r["lower"]]),
        u=np.array(r["upper"]),
        verbose=False,
        eps_abs=1e-5,
        eps_rel=1e-5,
        max_iter=2000,
        polishing=True,
    )


def continue_setup(solver, q, seconds=1e10):
    solver.update_settings(**CONTINUE, time_limit=seconds)
    # The 1.0.4 binding otherwise retains the previous status upon exhausting
    # the new iteration limit. Refresh the identical linear objective.
    solver.update(q=q)


def conventional(p, reset):
    solver = osqp.OSQP()
    solver.setup(**arrays(p))
    if p["warm"] is not None:
        solver.warm_start(x=np.array(p["warm"]))
    first = solver.solve(raise_error=False)
    r = p["rows"]
    same(first.x.tolist(), r["candidate"], "original solution differs")
    if reset:
        continue_setup(solver, np.array(p["q"]))
    else:
        solver.update_settings(**CONTINUE)
    second = solver.solve(raise_error=False)
    diag = diagnostics(second, solver, np.array(p["P"]), np.array(p["q"]), np.array(r["matrix"]))
    _, ratio = constraints.worst(r, diag["x"])
    return {"continued": diag, "max_ratio": float(ratio)}


def analyze():
    values = collect()
    for item in values.values():
        p = item["problem"]
        item.update(conventional(p, False))
        a = p["osqp"]
        print(
            item["jobs"][0],
            a["info"]["status"],
            a["info"]["status_polish"],
            a["info"]["prim_res"],
            a["primal_threshold_bounds"],
            a["info"]["dual_res"],
            a["dual_threshold"],
            item["continued"]["info"]["iter"],
            item["max_ratio"],
        )
    return values


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    result = analyze()
    with args.out.open("xb") as f:
        f.write(gzip.compress(canonical_bytes(result), mtime=0))
