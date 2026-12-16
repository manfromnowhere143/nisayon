"""Recompute trial 9 under all subsets of its three late validations, at two physics steps."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
from time import monotonic_ns, process_time_ns

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest, write_json

from ..ricci_service.pins import SCREEN
from ..ricci_timing.review import checked
from ..ricci_warning.cases import case
from .protocol import HERE
from .reader import Archive
from .score import paired, summarize

JOBS = (31, 241, 242)
SUBSETS = tuple(subset for n in range(4) for subset in combinations(JOBS, n))


def group(step):
    from ..ricci_service.screen import execute

    t = process_time_ns()
    folder = HERE.parent / "ricci_service/evidence/screen"
    index = checked(folder / "index.json", SCREEN)
    name = f"{step}-7A-0-600.json"
    prior = checked(folder / name, index["files"][name])
    spec = case(7, "A", False) | dict(name="7A-0", rule="original", action="seat")
    rows = {}
    paths = {}
    for subset in SUBSETS:
        row, path = execute(spec | dict(delay=list(subset)), step)
        if subset in ((), (31,)):
            old = next(r for r in prior if r["delay"] == list(subset))
            for key, val in row.items():
                same(val, old[key], "different N126 control")
        rows[subset] = row
        paths[subset] = path
    contrasts = []
    for left in SUBSETS:
        for j in JOBS:
            if j in left:
                continue
            right = tuple(sorted((*left, j)))
            a, b = paths[left], paths[right]
            pair = paired(a, b, j)
            exposed = min(len(a), len(b)) > j
            if exposed:
                require(pair["matched"], "different prefix")
                veto = str(j) in rows[left]["vetoes"]
                same(pair["first"]["issued"], None if veto else j, "unexpected output change")
            else:
                same(a, b, "change before exposure")
            contrasts.append(dict(base=left, add=j, reached=exposed, **pair))
    return dict(step_ms=step, trials=list(rows.values()), pairs=contrasts), process_time_ns() - t


def run(out):
    from ..ricci_timing.loss import history
    from ..ricci_timing.plant import check_assets

    t = monotonic_ns()
    check_assets()
    archive = Archive.published()
    p, _ = archive.read(9)
    trial = summarize(p)
    same(
        [trial[k] for k in ("block", "late", "expired", "unscheduled", "empty")],
        [7, JOBS, [], [], []],
        "not the observed worker schedule",
    )
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(group, (2, 1)))
    original = results[0][0]["trials"][-1]
    same(original["history"], digest(history(p["events"])), "different loss history")
    same(original["measured"], trial["measured"], "different task score")
    same(original["vetoes"], trial["vetoes"], "different guard")
    write_json(
        out,
        dict(
            index=archive.study.index,
            packet=archive.study.records[9]["packet"],
            reference=SCREEN,
            program=file_digest(Path(__file__)),
            plan=file_digest(HERE / "LOSSES.md"),
            groups=[g for g, _ in results],
            task_cpu_ns=sum(n for _, n in results),
            wall_ns=monotonic_ns() - t,
        ),
    )
    print(file_digest(out))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    run(cli.parse_args().out)
