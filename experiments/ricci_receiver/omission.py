"""Change one worker dispatch on three exposed resets. No elapsed-time assumptions elsewhere."""

import argparse
from pathlib import Path
from time import monotonic_ns, process_time_ns

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest, write_json

from ..ricci_service.pins import SCREEN
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from ..ricci_warning.cases import MISSES, case
from .protocol import BLOCKS, HERE, sources

SCHEDULES = ("timely", "late", "omitted")


def execute(block, mode):
    from ..ricci_state.trial import Direct, simulation
    from ..ricci_warning.runtime import Instrument

    j = MISSES[block]
    spec = case(block, "A", mode == "late") | dict(rule="original", action="seat")
    observations = {}

    class Fixed(Direct):
        def __init__(self, events):
            self.engine = Instrument(digest(spec), "A", spec, fixed=True)
            self.initial = self.engine.controller.initial
            self.worker_cpu = 0

        def start(self, job):
            i = job["tick"]
            if i == j and mode == "omitted":
                return None
            reply = self.engine.compute(job)
            received = job["target"] + (22_000_000 if mode == "late" and i == j else PERIOD)
            message = dict(reply, sent=job["target"])
            observations[i] = self.engine.resolve(message, digest(message), received)
            return dict(reply=reply, validated=received)

    # simulation() constructs a fresh local execution namespace for this branch.
    run = simulation(spec)
    run.__globals__["Direct"] = Fixed
    record, verdict = run(spec)
    path = history(record["events"])
    row = dict(
        schedule=mode,
        initial=record["trace"]["hashes"]["initial"],
        history=digest(path),
        measured=verdict,
        vetoes={str(i): d["reasons"] for i, d in observations.items() if d["reasons"]},
        fallback=[r["tick"] for r in record["events"] if not r["issued"]["accept"]],
    )
    return row, path, observations


def reference(block):
    folder = HERE.parent / "ricci_service/evidence/screen"
    index = checked(folder / "index.json", SCREEN)
    name = f"2-{block}A-0-600.json"
    rows = checked(folder / name, index["files"][name])
    return [next(r for r in rows if r["delay"] == delay) for delay in ([], [MISSES[block]])]


def group(block):
    j = MISSES[block]
    control, late, omitted = [execute(block, mode) for mode in SCHEDULES]
    for branch, old in zip((control, late), reference(block), strict=True):
        for key in ("initial", "history", "measured", "vetoes", "fallback"):
            same(branch[0][key], old[key], f"N126 changed {key}")
    _, a, left = late
    _, b, right = omitted
    require(j in left and j not in right and min(len(a), len(b)) > j + 1, "missing contrast")
    same(a[: j + 1], b[: j + 1], "different physical prefix")
    same(a[j + 1][0], b[j + 1][0], "different next sample")
    same(a[j + 1][2:], b[j + 1][2:], "unexpected input or physical response")
    same(left[j + 1]["before"], left[j]["after"], "lost completed state")
    same(right[j + 1]["before"], right[j - 1]["after"], "unexpected skipped update")
    state = {}
    for k in ("before", "estimate", "after"):
        first = next(
            (t for t in range(j + 1, min(len(a), len(b))) if left[t][k] != right[t][k]), None
        )
        state[k] = dict(first=first, late=left[j + 1][k], omitted=right[j + 1][k])
    return dict(
        block=block,
        focus=j,
        trials=[r[0] for r in (control, late, omitted)],
        prefix=digest(a[: j + 1]),
        first=compare(a, b),
        next_worker=state,
        shared_ticks=min(len(a), len(b)),
    )


def run(path):
    from ..ricci_timing.plant import check_assets

    check_assets()
    t, cpu = monotonic_ns(), process_time_ns()
    data = [group(b) for b in BLOCKS]
    write_json(
        path,
        dict(
            sources=digest(sources()),
            reference=SCREEN,
            plan=file_digest(HERE / "CALENDAR.md"),
            program=file_digest(Path(__file__)),
            groups=data,
            cpu_ns=process_time_ns() - cpu,
            wall_ns=monotonic_ns() - t,
        ),
    )
    print(file_digest(path))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
