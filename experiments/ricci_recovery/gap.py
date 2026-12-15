"""Reconstruct the third OSQP test, which the pinned Python info omits."""

import argparse
import io
import math
import re
from contextlib import redirect_stdout
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import write_json

from ..ricci_timing.review import checked
from . import panel


def dot(left, right):
    return math.fsum(u * v for u, v in zip(left, right, strict=True))


def reconstruct(problem):
    original = problem["osqp"]
    rows = problem["rows"]
    x, y = original["x"], original["y"]
    # On a missing lower side, project a negative multiplier to zero
    # before forming the support function of the constraint interval.
    support = math.fsum(
        multiplier * ((hi if multiplier > 0 else lo) or 0.0)
        for lo, hi, multiplier in zip(rows["lower"], rows["upper"], y, strict=True)
    )
    px = [dot(row, x) for row in problem["P"]]
    terms = [dot(x, px), dot(problem["q"], x), support]
    gap = math.fsum(terms)
    settings = original["settings"]
    threshold = settings["eps_abs"] + settings["eps_rel"] * max(map(abs, terms))
    return {"terms": terms, "gap": gap, "limit": threshold}


def verbose(problem):
    # Only re-solve the six already exposed objectives. No timing comparison.
    import numpy as np
    import osqp

    from .problems import arrays

    out = io.StringIO()
    with redirect_stdout(out):
        solver = osqp.OSQP()
        solver.setup(**(arrays(problem) | {"verbose": True}))
        if problem["warm"] is not None:
            solver.warm_start(x=np.array(problem["warm"]))
        result = solver.solve(raise_error=False)
    raw = out.getvalue()
    require("duality gap: on" in raw, "gap check not confirmed")
    same(result.x.tolist(), problem["osqp"]["x"], "different primal")
    same(result.y.tolist(), problem["osqp"]["y"], "different dual")
    same(result.info.status, problem["osqp"]["info"]["status"], "different solver result")
    lines = re.findall(r"^duality gap:\s+([-+0-9.e]+)", raw, flags=re.MULTILINE)
    require(len(lines) == 1, "missing solver gap")
    return float(lines[0])


def verify(systems, reported=None):
    rows = []
    for i, item in enumerate(systems.values()):
        p = item["problem"]
        gap = reconstruct(p)
        printed = verbose(p) if reported is None else reported[i]["printed"]
        require(math.isclose(printed, gap["gap"], rel_tol=5e-5), "solver gap disagrees")
        a = p["osqp"]
        require(a["info"]["prim_res"] < a["primal_threshold_bounds"][0], "primal check")
        require(a["info"]["dual_res"] < a["dual_threshold"], "dual check")
        require(abs(gap["gap"]) < gap["limit"] * a["relaxed_factor"], "final gap")
        same(abs(gap["gap"]) >= gap["limit"], a["info"]["status_val"] == 2, "nominal gap")
        rows.append(dict(jobs=item["jobs"], printed=printed, **gap))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    from .screen import PROBLEMS

    values = verify(checked(panel.HERE / "evidence/problems.json.gz", PROBLEMS))
    write_json(args.out, values)
    for row in values:
        print(row["jobs"][0], row["printed"], row["gap"], row["limit"])
