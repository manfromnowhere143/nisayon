"""Fixed, exposed histories. No simulator, policy or runtime dependency."""

from collections import defaultdict
from itertools import combinations

from examples.qualification.actuator_receipt import schedule_review
from examples.qualification.actuator_receipt.review import FOLDER, PINS
from nisayon.engine.contact_rules import pin, require
from nisayon.engine.io import digest

CASES = {
    "recovery": ("boundary", 2, "edge", 531),
    "retry": ("workload", 5, "stall/7", 333),
}
STEP = 2_000_000
N = 10
SCHEMA = "nisayon.g1.actuation.v1"


def collisions():
    # Enumerate subsets directly. The reader also checks the complete
    # inverse image of each measured triple using the engine.
    by_summary = defaultdict(list)
    for count in range(9):
        for group in combinations(range(1, 9), count):
            key = count, sum(group), sum(k * k for k in group)
            by_summary[key].append(list(group))
    return [v for _, v in sorted(by_summary.items()) if len(v) > 1]


def manifest(case, bindings, run_id):
    require(case in CASES, "unknown G1 history")
    phase, index, origin, interval = CASES[case]
    frame = schedule_review.histories(FOLDER, PINS, phase)[origin]
    template = schedule_review.manifest(bindings, run_id, {origin: frame}, phase)
    (slot,) = (entry for entry in template["assignments"] if entry["gate"] == "receiver")
    tests = [[]] + [mask for pair in collisions() for mask in pair]
    return {
        "case": case,
        "run_id": pin(run_id),
        "bindings": bindings,
        "parent": {"phase": phase, "index": index, "sha256": PINS[phase]},
        "step_ns": STEP,
        "steps_per_interval": N,
        "group": 0,
        "rule": "Frozen G1 task with imposed service. Exposed conditions. No admission.",
        "assignments": [dict(slot, interval=interval, disabled=mask) for mask in tests],
    }, frame


def request(spec, i):
    return {"plan": digest(spec), "index": i, **spec["assignments"][i]}
