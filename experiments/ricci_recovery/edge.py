"""Isolate the real clock gates at N123 trial 10, tick 349. Stop before dispatch."""

import argparse
from pathlib import Path
from time import monotonic_ns
from types import FunctionType

from nisayon.engine.contact_rules import same
from nisayon.engine.io import digest, write_json

from ..ricci_timing.pace import staged
from ..ricci_timing.review import checked
from . import confirm, service

HOLDS = (
    (None, 0),
    ("checked", 16_500_000),
    ("checked", 20_500_000),
    ("launch", 17_500_000),
    ("qualified", 19_000_000),
    ("returned", 41_000_000),
)


class EndOfCall(Exception):
    """No synthetic receiver outcome after the measured call."""


def probe(control, stage, until):
    class Probe(service.Instrument):
        def compute(self, job):
            if job["tick"] != 349:
                return super().compute(job)
            self.fixed = False
            mark = self.engine.mark

            def pause(name):
                if name == stage:
                    staged(start + until)
                return mark(name)

            self.engine.mark = pause
            self.engine.clock = lambda: job["target"] + (monotonic_ns() - start)
            start = monotonic_ns()
            reply = super().compute(job)
            elapsed = monotonic_ns() - start
            diag, log = control["jobs"][349]
            same(self.before, diag["before"], "changed incoming primal")
            same(digest(self.meta["estimate"]), diag["estimate"], "changed observation")
            same(self.engine.log["first"], log["first"], "different primary")
            raise EndOfCall(
                dict(
                    stage=stage,
                    hold_until_ns=until,
                    elapsed_ns=elapsed,
                    qp=self.engine.log,
                    before=self.before,
                    candidate=self.candidate,
                    estimate=diag["estimate"],
                    accept=reply["accept"],
                    reasons=self.meta["guard"]["reasons"],
                )
            )

    base = service.controlled
    run = FunctionType(base.__code__, {**base.__globals__, "Instrument": Probe})
    try:
        run(control["spec"])
    except EndOfCall as end:
        return end.args[0]
    raise ValueError("did not reach the probe")


def run():
    pin = confirm.CONTROLLED[10]
    control = checked(confirm.BASE / "controlled/10.json.gz", pin)[2]
    same(control["spec"]["policy"], "C", "wrong policy")
    return {"controlled": pin, "tick": 349, "calls": [probe(control, *h) for h in HOLDS]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    result = run()
    write_json(args.out, result)
    for call in result["calls"]:
        print(call["stage"], call["elapsed_ns"], call["qp"]["route"], call["accept"])
