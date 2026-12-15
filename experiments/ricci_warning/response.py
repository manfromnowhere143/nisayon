"""Follow up on the original Seat grid. Recreate trajectories, never change a request."""

from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

from nisayon.engine.contact_rules import same
from nisayon.engine.io import digest

from ..ricci_recovery import service
from . import compare, sweep, trace
from .actions import Request
from .runtime import local


def inspect(task):
    expected, transfer = task
    name, tick = expected["name"], expected["tick"]

    class Observe(service.Instrument):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            self.adjust = Request(self.solver, "seat")

        def compute(self, job):
            self.adjust.begin(job["tick"])
            if job["tick"] == tick:
                self.adjust.issue()
            return super().compute(job)

    adapter = SimpleNamespace(
        trial=service.trial,
        controlled=service.controlled,
        PERIOD=service.PERIOD,
        Instrument=Observe,
    )
    result, h, packet = local(trace.capture, service=adapter)(sweep.spec(name))
    same(result["history"], expected["history"], "changed motion")
    same(result["measured"], expected["measured"], "changed outcome")
    same(digest(h[:tick]), expected["prefix"], "changed prefix")
    rows = packet["rows"][transfer : transfer + 50]
    return dict(
        name=name,
        tick=tick,
        transfer=transfer,
        history=result["history"],
        load_N=[r["sensor"]["foot_wrench"][0][2] for r in rows],
        unreliable=[r["tick"] for r in rows if not r["estimate"]["contact_reliable"][0]],
        not_in_stance=[r["tick"] for r in rows if not r["stance"][0]],
    )


def run():
    grid = compare.windows()
    tasks = []
    for name, (t, lost) in sweep.LOSSES.items():
        ticks = [t, t + 1]
        if name == "7D-0":
            ticks.extend([lost, lost + 1])
        tasks.extend((grid[name, tick, "seat"], t) for tick in ticks)
    with ProcessPoolExecutor(max_workers=3) as pool:
        return list(pool.map(inspect, tasks))


if __name__ == "__main__":
    from pathlib import Path
    from sys import argv

    from nisayon.engine.io import file_digest, write_json

    out = Path(argv[1])
    write_json(out, run())
    print(file_digest(out))
