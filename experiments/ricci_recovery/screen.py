"""Compare one continued OSQP solve and the pinned native PIQP bridge offline."""

import argparse
from pathlib import Path

import numpy as np
import osqp
import piqp

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import write_json

from ..ricci_deadline.constraints import worst
from ..ricci_numerics04.numerical_solver import NumericalSolver
from ..ricci_timing.review import checked
from .problems import HERE, analyze, arrays, conventional

PROBLEMS = "b6d46632b9760b26ed198d3d6d329d9b009f6221199f4836540636d4ea4eb044"


def limits(p):
    # These are interruption diagnostics only. Neither cap is a policy.
    base = osqp.OSQP()
    base.setup(**arrays(p), time_limit=1e-9)
    tiny = base.solve(raise_error=False)
    pi = NumericalSolver()
    pi.setup(**arrays(p))
    settings = pi.solver.settings
    require(not any(hasattr(settings, k) for k in ("time_limit", "timeout")), "new PIQP API")
    require(not any(hasattr(pi.solver, k) for k in ("interrupt", "cancel")), "new PIQP API")
    settings.max_iter = 1
    result = pi.solve()
    require(result.info.status_val == 0 and tiny.info.status_val == 8, "unexpected interruption")
    return {
        "osqp": tiny.info.status,
        "piqp": result.info.status,
        "piqp_iterations": result.info.iter,
    }


def screen(replay=False):
    records = checked(HERE / "evidence/problems.json.gz", PROBLEMS)
    if replay:
        same(analyze(), records, "active reconstruction changed")
    rows = []
    for item in records.values():
        p = item["problem"]
        retry = conventional(p, True)
        pi = NumericalSolver()
        pi.setup(**arrays(p))
        if p["warm"] is not None:
            pi.warm_start(x=np.array(p["warm"]))
        proposed = pi.solve()
        info = pi.solver.result.info
        x = proposed.x
        _, ratio = worst(p["rows"], x.tolist())
        rows.append(
            {
                "jobs": item["jobs"],
                "reset": retry,
                "piqp": {
                    "version": piqp.__version__,
                    "status": proposed.info.status,
                    "iterations": proposed.info.iter,
                    "max_ratio": float(ratio),
                    "primal": info.primal_res,
                    "dual": info.dual_res,
                    "objective": float(0.5 * x @ np.array(p["P"]) @ x + np.array(p["q"]) @ x),
                    "x": x.tolist(),
                },
            }
        )
    return {
        "problems": PROBLEMS,
        "limits": limits(next(iter(records.values()))["problem"]),
        "rows": rows,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save", type=Path)
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    result = screen(args.replay)
    if args.save:
        write_json(args.save, result)
    else:
        from .pins import SCREEN

        same(checked(HERE / "evidence/screen.json", SCREEN), result, "changed screening")
    print(result["limits"])
    for r in result["rows"]:
        print(
            r["jobs"][0],
            r["reset"]["continued"]["info"]["status"],
            r["reset"]["max_ratio"],
            r["piqp"]["max_ratio"],
        )
