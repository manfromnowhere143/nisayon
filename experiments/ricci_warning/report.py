"""Verify the published N125 packet without importing the native simulation stack."""

import json
from collections import Counter

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import decode_json, file_digest

from ..ricci_recovery.report import aggregate
from ..ricci_timing.review import checked
from . import audit, figure, mechanism, pins
from .cases import DATA, HERE


def sources(plan):
    for name, sha in plan["sources"].items():
        same(file_digest(HERE / name), sha, f"changed source {name}")


def summarize(index, trials):
    results = [t.get("result", t)["measured"] for t in trials]
    return dict(
        services=len(results),
        intervals=sum(r["ticks"] for r in results),
        wall_s=index["elapsed_ns"] / 1e9,
        process_s=sum(r["cpu_ns"] for r in trials) / 1e9,
        outcomes=dict(Counter(r["outcome"] for r in results)),
        violations=dict(Counter(k for r in results for k in r["violations"])),
    )


def controls():
    folder = DATA / "trace"
    index = checked(folder / "index.json", pins.TRACE)
    plan = checked(folder / "plan.json", index["plan"])
    sources(plan)
    names = [f"{b}{a}-{late}" for b, a in plan["order"] for late in (0, 1)]
    same(names, [t["name"] for t in index["trials"]], "different pair order")
    for t in index["trials"]:
        same(decode_json((folder / (t["name"] + ".json")).read_bytes()), t, "different trace")
    rows = mechanism.run()
    same(rows, checked(DATA / "mechanism.json", pins.MECHANISM), "changed support analysis")
    return summarize(index, index["trials"]) | {"matched": sum(r["matched"] for r in rows)}


def interventions():
    folder = DATA / "windows"
    index = checked(folder / "index.json", pins.WINDOWS)
    plan = checked(folder / "plan.json", index["plan"])
    same(plan["trace"], pins.TRACE, "wrong control")
    sources(plan)
    trials = []
    for i, (spec, pin) in enumerate(zip(plan["tasks"], index["trials"], strict=True)):
        item = checked(folder / f"{i:03}.json", pin)
        r = item["result"]
        same([r["name"], r["tick"], r["action"]], spec, "grid assignment changed")
        trials.append(item)
    require((HERE / "load.svg").read_bytes() == figure.chart(), "different figure")
    return summarize(index, trials)


def signals():
    folder = DATA / "comparison"
    index = checked(folder / "index.json", pins.COMPARISON)

    def read(name):
        return checked(folder / name, index["files"][name])

    plan, result = read("plan.json"), read("result.json")
    same(plan["windows"], pins.WINDOWS, "wrong grid")
    sources(plan)
    trials = []
    for i, ((name, tick, action), rule) in enumerate(plan["tasks"]):
        item = read(f"{i:02}.json")
        r = item["result"]
        same(
            [name, tick, action, rule],
            [r["name"], r["tick"], result["action"], r["rule"]],
            "wrong treatment",
        )
        trials.append(item)
    same(len(trials) + 2, len(index["files"]), "unaccounted branch")
    return dict(
        extra=summarize(index, trials),
        actions=result["actions"],
        comparison=result["summary"],
        selected=result["selected"],
    )


def paced():
    result = audit.development(DATA / "measured", pins.MEASURED, False)
    rows = result["trials"]
    saved = checked(DATA / "development.json", pins.DEVELOPMENT)
    same(result, saved | {"decision": None}, "measured record mismatch")
    same(audit.gate(rows), saved["decision"], "incorrect development decision")
    stats = aggregate(rows)
    return dict(
        outcomes=stats["outcomes"],
        jobs=stats["started"],
        late=stats["late"],
        missed=stats["missed"],
        fallbacks=stats["fallbacks"],
        vetoes=stats["vetoes"],
        reasons=stats["reasons"],
        worker_s=stats["worker_cpu_ns"] / 1e9,
        driver_s=stats["driver_cpu_ns"] / 1e9,
        wall_with_drain_s=stats["wall_ns"] / 1e9,
        signal_s=sum(r["signal_ns"]["sum"] for r in rows) / 1e9,
        decision_from_native_replay=saved["decision"],
    )


def review():
    return dict(
        original=controls(),
        grid=interventions(),
        **signals(),
        measured=paced(),
        runner=checked(DATA / "costs.json", pins.COSTS),
    )


if __name__ == "__main__":
    print(json.dumps(review(), indent=2))
