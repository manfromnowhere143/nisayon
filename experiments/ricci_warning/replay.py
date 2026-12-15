"""Regenerate frozen development runs from reset in the original native environment."""

from concurrent.futures import ProcessPoolExecutor

from nisayon.engine.contact_rules import same
from nisayon.engine.io import digest

from ..ricci_timing.review import checked
from . import audit, compare, pins, response, sweep, trace
from .cases import DATA


def original(entry):
    name = entry["name"]
    result, history, raw = trace.capture(sweep.spec(name))
    same(result, {k: entry[k] for k in result}, "original trajectory changed")
    stored = checked(DATA / "trace" / (name + ".json.gz"), entry["sha"])
    same(digest(raw), digest(stored), "trace contents changed")
    return len(history)


def branch(key):
    return sweep.execute(*key)


def warning(task):
    return compare.execute(task)["result"]


def run():
    trace_index = checked(DATA / "trace/index.json", pins.TRACE)
    with ProcessPoolExecutor(max_workers=4) as pool:
        ticks = sum(pool.map(original, trace_index["trials"]))
        print("Original intervals", ticks, flush=True)
        branches = compare.windows()
        for key, actual in zip(branches, pool.map(branch, branches), strict=True):
            same(actual, branches[key], f"changed intervention {key}")
        print("Interventions", len(branches), flush=True)
        table, action, rows, work = compare.plan()
        extra = list(pool.map(warning, work.items()))

    folder = DATA / "comparison"
    index = checked(folder / "index.json", pins.COMPARISON)
    for i, item in enumerate(extra):
        name = f"{i:02}.json"
        same(item, checked(folder / name, index["files"][name])["result"], "changed branch")
    same(
        compare.decide(table, action, rows, extra),
        checked(folder / "result.json", index["files"]["result.json"]),
        "different comparison",
    )
    print("Rule evaluations", len(rows), flush=True)
    same(response.run(), checked(DATA / "response.json", pins.RESPONSE), "changed loads")
    measured = audit.development(DATA / "measured", pins.MEASURED, True)
    same(measured, checked(DATA / "development.json", pins.DEVELOPMENT), "changed development")
    print(measured["decision"])


if __name__ == "__main__":
    run()
