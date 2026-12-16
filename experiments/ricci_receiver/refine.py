"""After the factorial comparison, check only the two schedules that stopped.

Use the N126 row probe and integration grid unchanged. Reconstruct both
controllers from reset for each step. This is a sensitivity check on one
contact model, with no correction, host pacing, or fresh conditions.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic_ns, process_time_ns

from nisayon.engine.contact_rules import same
from nisayon.engine.io import file_digest, write_json

from ..ricci_service.pins import RESOLUTION
from ..ricci_timing.review import checked
from ..ricci_warning.cases import case
from .losses import JOBS
from .protocol import DATA, HERE


def group(us):
    from ..ricci_service import resolution
    from ..ricci_warning.runtime import local
    from .pins import LOSSES

    cpu = process_time_ns()

    def triple(block, arm, late):
        same([block, arm, late], [7, "A", True], "changed assignment")
        return case(block, arm, late) | dict(delay=list(JOBS))

    directory = HERE.parent / "ricci_service/evidence/resolution"
    index = checked(directory / "index.json", RESOLUTION)
    name = f"{us}.json"
    previous = checked(directory / name, index["files"][name])
    single, left = resolution.execute(us, "loss")
    same(single, previous["rows"]["loss"], "different single-loss control")
    three, right = local(resolution.execute, case=triple)(us, "three")
    same(single["initial"], three["initial"], "different starting state")
    same(single["recipe"], three["recipe"], "different contact parameters")
    if us >= 1000:
        panel = checked(DATA / "losses.json", LOSSES)
        matrix = next(row for row in panel["groups"] if row["step_ms"] * 1000 == us)
        for k in ("initial", "history", "measured", "fallback"):
            same(three[k], matrix["trials"][-1][k], "probe changed the trajectory")
    changes = resolution.contrast(left, right, 241)
    return dict(step_us=us, single=single, three=three, changes=changes), process_time_ns() - cpu


def run(path):
    from ..ricci_service.resolution import STEPS
    from ..ricci_timing.plant import check_assets
    from .pins import LOSSES

    check_assets()
    start = monotonic_ns()
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(group, STEPS))
    write_json(
        path,
        dict(
            program=file_digest(Path(__file__)),
            control=RESOLUTION,
            losses=LOSSES,
            probe=file_digest(HERE.parent / "ricci_service/resolution.py"),
            groups=[r for r, _ in results],
            task_cpu_ns=sum(t for _, t in results),
            wall_ns=monotonic_ns() - start,
        ),
    )
    print(file_digest(path))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
