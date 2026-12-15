"""Exploratory all-start comparison on the same resets. Never part of selection."""

import argparse
from pathlib import Path
from types import FunctionType

import numpy as np

from nisayon.engine.contact_rules import COLUMNS, require, same
from nisayon.engine.io import digest, write_json

from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from . import panel, service


def contact(x):
    # These are QP forces, not observed ground reactions. Exclude points below
    # one newton to avoid interpreting ratios at unloaded contacts.
    forces = x[-24:].reshape(8, 3)
    load = forces[:, 2]
    active = load >= 1
    slack = 0.42 * load[active] - np.max(np.abs(forces[active, :2]), axis=1)
    return {
        "normal_N": load.reshape(2, 4).sum(axis=1).tolist(),
        "loaded": int(active.sum()),
        "min_face_slack_N": float(slack.min()) if active.any() else None,
    }


def execute(spec):
    samples = []

    class Observe(service.Instrument):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # bind() created a private namespace for this instance. Decorate
            # only its local function. Both qualifications see the same matrix.
            run = self.engine.run

            def watch(controller, P, q, A, lo, hi, qualify):
                proposed = []

                def record(result):
                    verdict = qualify(result)
                    proposed.append(result.x.copy() if result.x is not None else None)
                    return verdict

                result = run(controller, P, q, A, lo, hi, record)
                if self.engine.log["route"] == "rescue":
                    first, second = proposed

                    def cost(x):
                        return float(0.5 * x @ P @ x + q @ x)

                    samples.append(
                        {
                            "tick": self.engine.target // service.PERIOD,
                            "primary_cost": cost(first),
                            "second_cost": cost(second),
                            "primary": contact(first),
                            "second": contact(second),
                            "ankle_delta": float(second[17] - first[17]),
                        }
                    )
                return result

            self.solver.solve.__func__.__globals__["run"] = watch

    base = service.controlled
    run = FunctionType(base.__code__, {**base.__globals__, "Instrument": Observe})
    record, verdict, jobs = run(spec)
    h = history(record["events"])
    same(
        [r["tick"] for r in samples],
        [d["tick"] for d, log in jobs if log["route"] == "rescue"],
        "missing qualification",
    )
    row = {
        "block": spec["block"],
        "policy": spec["policy"],
        "history": digest(h),
        "delay": spec["delay"],
        "measured": verdict,
        "samples": samples,
        "vetoes": [d["tick"] for d, _ in jobs if d["reasons"]],
    }
    return row, h, record["trace"]["rows"]


def block(specs):
    rows = []
    for spec in sorted(specs, key=lambda x: x["policy"]):
        row, h, signals = execute(spec | {"pressure": []})
        if spec["policy"] == "A":
            ref, base = h, signals
        else:
            diff = compare(ref, h)
            row["first_change"] = diff
            if spec["policy"] in "BC":
                if row["samples"]:
                    t = row["samples"][0]["tick"]
                    same(diff["issued"], t, "earlier torque change")
                    same(ref[:t], h[:t], "unmatched intervention")
                    same(ref[t][0], h[t][0], "changed input")
                    same(ref[t][2:], h[t][2:], "unexpected instantaneous effect")
                else:
                    same(h, ref, "unexplained divergence")
            row["peak_difference"] = {}
            for name in ("right_x", "right_y", "tray_z", "tilt"):
                j = COLUMNS.index(name)
                row["peak_difference"][name] = max(
                    abs(a[j] - b[j]) for a, b in zip(base, signals, strict=False)
                )
        rows.append(row)
        print(
            spec["block"],
            spec["policy"],
            row["measured"]["outcome"],
            len(row["samples"]),
            flush=True,
        )
    return rows


def run(pin):
    index = checked(panel.HERE / "evidence/confirmation/index.json", pin)
    panel.validate(index["plan"])
    specs = panel.assignments(index["plan"])
    require(len(specs) == len(index["trials"]) == 32, "wrong enrollment")
    return {"panel": pin, "blocks": [block(specs[i : i + 4]) for i in range(0, len(specs), 4)]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pin")
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    write_json(args.out, run(args.pin))
