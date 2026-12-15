"""A finite intake comparison. The inputs are exposed and all damage is in memory."""

import hashlib
import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from nisayon import __version__
from nisayon.evaluation.external import assess_inventory, native_inventory
from nisayon.evaluation.first_case import read_document
from nisayon.evaluation.schema import Malformed


def panel(source):
    # Reload for each control. Never alter a recorded run on disk.
    for name in (
        "original",
        "failure_last",
        "last_outcome",
        "middle_observation",
        "missing_reset",
        "missing_stamp",
        "missing_run",
        "empty_trace",
        "repeated_index",
        "null_result",
        "boolean_height",
        "truncated_action",
        "replaced_run",
    ):
        d = read_document(source)
        runs = d["runs"]
        last = runs[-1]["trace"][-1]
        middle = runs[32]["trace"][13]
        if name == "failure_last":
            index = next(i for i, r in enumerate(runs) if r["task_outcome"] == "failed")
            runs.append(runs.pop(index))
        elif name == "last_outcome":
            del last["task_success"]
        elif name == "middle_observation":
            del middle["observation_sha256"]
        elif name == "missing_reset":
            del runs[-1]["initial_state_sha256"]
        elif name == "missing_stamp":
            del last["observation_capture"]["components"]["cube_pos"]["simulation_s"]
        elif name == "missing_run":
            runs.pop()
        elif name == "empty_trace":
            runs[-1]["trace"] = []
        elif name == "repeated_index":
            middle["step"] -= 1
        elif name == "null_result":
            last["task_success"] = None
        elif name == "boolean_height":
            last["cube_height_m"] = False
        elif name == "truncated_action":
            last["executed_action"].pop()
        elif name == "replaced_run":
            runs[-1] = runs[-2]
        yield name, name in ("original", "failure_last"), d


def direct(doc):
    """Independent conventional scan for the declared faults on this exact Lift panel."""
    runs = doc["runs"]
    if sorted(r["id"] for r in runs) != sorted(a["run_id"] for a in doc["assignments"]):
        return False
    for run in runs:
        if not run.get("initial_state_sha256") or not run.get("trace"):
            return False
        for i, row in enumerate(run["trace"]):
            if row.get("step") != i or not row.get("observation_sha256"):
                return False
            if len(row["executed_action"]) != doc["case"]["predicates"]["action_dimension"]:
                return False
            if type(row.get("task_success")) is not bool or type(row.get("cube_height_m")) not in (
                float,
                int,
            ):
                return False
            components = row["observation_capture"]["components"]
            if not components or any(c.get("simulation_s") is None for c in components.values()):
                return False
    return True


def reader(document):
    try:
        return assess_inventory(native_inventory(document))["repair_comparison_applicable"]
    except Malformed:
        return False


def main():
    source = Path(sys.argv[1]) / "docs/experiments/results/lift-v3/bundle.json.gz"
    tests = {}
    for index, (name, expected, doc) in enumerate(panel(source)):
        outcomes = {}
        times = {"direct": [], "reader": []}
        for rep in range(4):
            arms = [direct, reader]
            if (index + rep) % 2:
                arms.reverse()
            for arm in arms:
                start = perf_counter_ns()
                answer = arm(doc)
                times[arm.__name__].append(perf_counter_ns() - start)
                if outcomes.setdefault(arm.__name__, answer) != answer:
                    raise RuntimeError("unstable eligibility")
        tests[name] = dict(expected=expected, applicable=outcomes, elapsed_ns=times)
    result = {
        "version": __version__,
        "source": hashlib.sha256(source.read_bytes()).hexdigest(),
        "tests": tests,
    }
    for arm in ("direct", "reader"):
        wrong = [row for row in tests.values() if row["applicable"][arm] != row["expected"]]
        result[arm] = {
            "correct": len(tests) - len(wrong),
            "false_ready": sum(not row["expected"] for row in wrong),
            "complete_blocked": sum(row["expected"] for row in wrong),
            "median_panel_ns": median(
                sum(row["elapsed_ns"][arm][r] for row in tests.values()) for r in range(4)
            ),
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
