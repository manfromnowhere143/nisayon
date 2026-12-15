"""Check the frozen grid and find first requests from the unaltered prefixes."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic_ns, process_time_ns

from nisayon.engine.contact_rules import same
from nisayon.engine.io import digest, file_digest, write_json

from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from .cases import DATA, HERE, capacity
from .signals import RULES, Sample, Warning
from .sweep import ACTIONS, LOSSES, TRACE, baseline, grid, spec

WINDOWS = "5d9e7a70df7d5627ad55a5358d25e127a73a37c9f39913e2e85c9d4cdc9ddf9d"
ORDER = ("support", "bank", "simple", "level", "rise")


def wins(score):
    return score["outcome"] == "supported"


def windows():
    path = DATA / "windows"
    index = checked(path / "index.json", WINDOWS)
    plan = checked(path / "plan.json", index["plan"])
    for name, pin in plan["sources"].items():
        same(file_digest(HERE / name), pin, "grid source changed")
    same(plan["tasks"], list(grid()), "different grid")
    result = {}
    for i, (key, pin) in enumerate(zip(grid(), index["trials"], strict=True)):
        r = checked(path / f"{i:03}.json", pin)["result"]
        same([r["name"], r["tick"], r["action"]], list(key), "wrong branch")
        result[key] = r
    return result


def ranking(results):
    table = {}
    for a in ACTIONS:
        groups = {n: [] for n in LOSSES}
        controls = 0
        for (name, tick, action), row in results.items():
            if a != action or not wins(row["measured"]):
                continue
            if name in groups:
                groups[name].append(tick)
            else:
                controls += 1
        table[a] = dict(
            windows=groups,
            score=[sum(bool(v) for k, v in groups.items() if k.endswith("-1")), controls],
        )
    return table, max(ACTIONS, key=lambda k: table[k]["score"])


def first(rows, rule):
    warn = Warning(rule)
    repeats = 0
    for j, r in enumerate(rows):
        warn.dispatch(j, repeats)
        s = r["sensor"]
        e = r["estimate"]
        if (
            s
            and e
            and warn.observe(
                j,
                Sample(
                    s["acquired_s"],
                    s["delivered_s"],
                    s["valid"],
                    s["gyro"],
                    s["foot_wrench"][0][2],
                    e["qpos"][3:7],
                    e["task_phase_s"],
                    e["contact_reliable"][0],
                    r["belief"]["trigger"],
                ),
            )
        ):
            break
        warn.finish(j, not r["reasons"])
        repeats = 0 if r["selected"]["accept"] else repeats + 1
    return warn.miss, warn.fired


def plan():
    index = checked(DATA / "trace/index.json", TRACE)
    branches = windows()
    table, action = ranking(branches)
    rows = []
    jobs = {}
    for entry in index["trials"]:
        name = entry["name"]
        raw = checked(DATA / "trace" / (name + ".json.gz"), entry["sha"])["rows"]
        for rule in RULES:
            miss, tick = first(raw, rule)
            same(miss, next(iter(entry["delay"]), None), "known loss disagreement")
            key = (name, tick, action)
            row = dict(name=name, rule=rule, miss=miss, tick=tick)
            if tick is None:
                row.update(source="original", history=entry["history"], measured=entry["measured"])
            elif key in branches:
                branch = branches[key]
                row.update(source="grid", history=branch["history"], measured=branch["measured"])
            else:
                jobs.setdefault(key, rule)
            rows.append(row)
    return table, action, rows, jobs


def execute(task):
    from .runtime import controlled

    (name, tick, action), rule = task
    start, cpu = monotonic_ns(), process_time_ns()
    ref = baseline(name)
    record, score, _, log = controlled(spec(name) | dict(action=action, rule=rule))
    same(log[-1][0][2], tick, "different first warning")
    h = history(record["events"])
    same(ref[:tick], h[:tick], "different prefix")
    same(ref[tick][0], h[tick][0], "different input")
    same(ref[tick][2:], h[tick][2:], "earlier physical effect")
    result = dict(
        name=name, tick=tick, rule=rule, history=digest(h), change=compare(ref, h), measured=score
    )
    print(name, rule, tick, score["outcome"], flush=True)
    return dict(result=result, wall_ns=monotonic_ns() - start, cpu_ns=process_time_ns() - cpu)


def decide(table, action, rows, extra):
    by_key = {(r["name"], r["tick"]): r for r in extra}
    for row in rows:
        if "source" not in row:
            r = by_key[row["name"], row["tick"]]
            row.update(source="branch", history=r["history"], measured=r["measured"])
    base = {r["name"]: wins(r["measured"]) for r in rows if r["rule"] == "original"}
    summary = {}
    for rule in RULES:
        group = [r for r in rows if r["rule"] == rule]

        def names(test, group=group):
            return [r["name"] for r in group if test(r["name"], r)]

        summary[rule] = dict(
            completed=sum(wins(r["measured"]) for r in group),
            rescued=names(lambda n, r: not base[n] and wins(r["measured"])),
            lost=names(lambda n, r: base[n] and not wins(r["measured"])),
            false=names(lambda n, r: base[n] and r["tick"] is not None),
            missed=names(
                lambda n, r: (
                    bool(r["miss"] is not None and table[action]["windows"].get(n))
                    and not wins(r["measured"])
                )
            ),
        )
    available = [rule for rule in ORDER if not summary[rule]["lost"] and summary[rule]["rescued"]]
    chosen = max(
        available, key=lambda k: (summary[k]["completed"], -len(summary[k]["false"])), default=None
    )
    return dict(actions=table, action=action, rows=rows, summary=summary, selected=chosen)


def collect(out):
    start = monotonic_ns()
    free = capacity(HERE, 96)
    table, action, rows, jobs = plan()
    files = ("compare.py", "runtime.py", "signals.py", "WARNINGS.md")
    write_json(
        out / "plan.json",
        dict(
            free=free,
            windows=WINDOWS,
            action=action,
            tasks=list(jobs.items()),
            sources={k: file_digest(HERE / k) for k in files},
        ),
    )
    work = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for j, item in enumerate(pool.map(execute, jobs.items())):
            write_json(out / f"{j:02}.json", item)
            work.append(item["result"])
    report = decide(table, action, rows, work)
    write_json(out / "result.json", report)
    write_json(
        out / "index.json",
        dict(
            files={p.name: file_digest(p) for p in sorted(out.glob("*.json"))},
            elapsed_ns=monotonic_ns() - start,
        ),
    )
    print(report["summary"], report["selected"])
    print(file_digest(out / "index.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    collect(parser.parse_args().out)
