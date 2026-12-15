"""Common synthetic paths for four frozen procedures. No robot or vault inputs."""

from __future__ import annotations

import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import beta

from .rules import CAP, evaluate

PATHS = 100_000
SEED = 1162026
BATCH = 2500


def scenarios():
    for q in (6, 12, 18):
        yield f"equal-{q}", 97, q, 0, "independent"
    yield "equal-shared", 97, 12, 0, "shared"
    yield "absolute-boundary", 90, 12, 12, "independent"
    yield "absolute-harm", 80, 12, 12, "independent"
    for q in (6, 12, 18):
        yield f"retained-boundary-{q}", 99, q, -5, "single"
    yield "retained-harm", 99, 12, -10, "single"
    yield "invalid-four-copies", 90, 12, 12, "unblocked"


def upper(k):
    return float(beta.ppf(0.95, k + 1, PATHS - k)) if k < PATHS else 1.0


def generate(rng, p, q, gap, mode):
    def draws():
        if mode == "unblocked":
            return rng.random((BATCH, CAP // 4)).repeat(4, axis=1)
        return rng.random((BATCH, CAP))

    target = draws() < p / 100
    ds = []
    for i in range(3):
        d = q if i and mode == "single" else gap
        u = draws()
        value = (u < (q + d) / 200).astype(np.int8) - (u >= (200 - q + d) / 200).astype(np.int8)
        ds.append(ds[0] if i and mode == "shared" else value)
    return target, ds


def trial(spec):
    index, name, p, q, gap, mode = spec
    start = time.process_time()
    rng = np.random.default_rng(np.random.SeedSequence([SEED, index]))
    alarms = 0
    output = {}
    for _ in range(PATHS // BATCH):
        outcomes, flag = evaluate(*generate(rng, p, q, gap, mode))
        alarms += int(np.count_nonzero(flag <= CAP))
        forced = outcomes["forced"][0]
        forced_with_alarm = np.where(flag <= outcomes["forced"][1], 0, forced)
        for method, (vote, length) in outcomes.items():
            summary = output.setdefault(
                method,
                dict(
                    accept=0,
                    reject=0,
                    holds=0,
                    hold_pairs=0,
                    raw_accept=0,
                    raw_reject=0,
                    raw_disagreement=0,
                    disagreement=0,
                    stops=np.zeros(CAP + 1, dtype=np.int64),
                ),
            )
            holds = flag <= length
            answer = np.where(holds, 0, vote)
            summary["raw_accept"] += int(np.count_nonzero(vote == 1))
            summary["raw_reject"] += int(np.count_nonzero(vote == -1))
            summary["raw_disagreement"] += int(np.count_nonzero(vote != forced))
            summary["disagreement"] += int(np.count_nonzero(answer != forced_with_alarm))
            summary["accept"] += int(np.count_nonzero(answer == 1))
            summary["reject"] += int(np.count_nonzero(answer == -1))
            summary["holds"] += int(np.count_nonzero(holds))
            summary["hold_pairs"] += int(flag[holds].sum())
            summary["stops"] += np.bincount(np.minimum(length, flag), minlength=CAP + 1)
    valid = mode != "unblocked"
    boundary = p == 90 or gap == -5
    for result in output.values():
        a, r = result["accept"], result["reject"]
        result["unresolved"] = PATHS - a - r
        result["pairs"] = int(result["stops"] @ np.arange(CAP + 1))
        result["stops"] = result["stops"][1:].tolist()
        result["mean_pairs"] = result["pairs"] / PATHS
        result["false_accept_upper"] = upper(a) if p <= 90 or gap <= -5 else None
        result["false_reject_upper"] = upper(r) if p >= 90 and gap >= -5 else None
        result["correct"] = None if boundary or not valid else (a if p > 90 and gap > -5 else r)
        result["pairs_per_correct"] = (
            result["pairs"] / result["correct"] if result["correct"] else None
        )
        result["complete_cost_per_correct"] = None
        result["null_check"] = (
            all((result[k] or 0) <= 0.055 for k in ("false_accept_upper", "false_reject_upper"))
            if valid
            else None
        )
    control = output["forced"]
    for result in output.values():
        result["useful"] = (
            None
            if boundary or not valid
            else (result["correct"] >= 0.8 * PATHS and result["unresolved"] <= 0.2 * PATHS)
        )
        result["matches_quality"] = (
            None
            if boundary or not valid
            else (
                result["correct"] >= control["correct"]
                and result["unresolved"] <= control["unresolved"]
            )
        )
    return dict(
        name=name,
        index=index,
        p_percent=p,
        q_percent=q,
        first_gap_pp=gap,
        mode=mode,
        paths=PATHS,
        monitor_full=alarms,
        monitor_upper=upper(alarms),
        monitor_gate=upper(alarms) <= 0.011 if valid else None,
        results=output,
    ), time.process_time() - start


def run(workers):
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        runs = list(pool.map(trial, [(i, *s) for i, s in enumerate(scenarios())]))
    rows = [r for r, _ in runs]
    return dict(seed=SEED, batch=BATCH, rows=rows), dict(
        workers=workers,
        wall_seconds=time.perf_counter() - start,
        worker_cpu_seconds=sum(cpu for _, cpu in runs),
    )


if __name__ == "__main__":
    import sys

    data, timing = run(3)
    destination = Path(sys.argv[1])
    with destination.open("x") as stream:
        json.dump(data, stream, sort_keys=True, separators=(",", ":"))
        stream.write("\n")
    print(json.dumps(timing))
