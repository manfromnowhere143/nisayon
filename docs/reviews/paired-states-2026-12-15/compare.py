"""Check the exposed state links and optionally replay the original Lift store."""

import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from nisayon import __version__
from nisayon.evaluation.decision import evaluate_bundle
from nisayon.evaluation.external import assess_inventory, native_inventory
from nisayon.evaluation.first_case import read_document
from nisayon.evaluation.fixtures import synthetic_trace_digests

SOURCE = "bf79241b66d352c9f89b62ce44ce1edced77991affa8b9b0f225657d741d196b"
MANIFEST = "b75849c19230a0a7d131b4aebf8e12aebb1b8ccaeba69e84a2427bf92c4a32e9"


def panel(source):
    for name in (
        "original",
        "explicit_reordered",
        "reproduction_pair",
        "last_pair",
        "reset_only",
        "first_input",
        "middle_input",
        "last_input",
        "missing_input",
        "malformed_input",
        "explicit_pair",
        "missing_then_conflict",
        "coherent_edit",
    ):
        doc = read_document(source)
        runs = doc["runs"]
        conf = doc["confirmation"]
        donor = runs[5]["initial_state_sha256"]
        target = runs[3] if name == "reproduction_pair" else runs[-1]
        assert donor != target["initial_state_sha256"]
        trace = target["trace"]
        if name in ("last_pair", "reproduction_pair", "explicit_pair", "reset_only"):
            target["initial_state_sha256"] = donor
        if name in ("last_pair", "reproduction_pair", "explicit_pair", "first_input"):
            trace[0]["state_before_sha256"] = donor
        if name in ("middle_input", "coherent_edit"):
            trace[13]["state_before_sha256"] = donor
        if name == "coherent_edit":
            trace[12]["state_after_sha256"] = donor
        if name in ("last_input", "missing_then_conflict"):
            trace[-1]["state_before_sha256"] = donor
        if name in ("missing_input", "missing_then_conflict"):
            del trace[4]["state_before_sha256"]
        if name == "malformed_input":
            trace[4]["state_before_sha256"] = "?"
        if name.startswith("explicit"):
            conf["assignments"] = [
                dict(condition_id=c, reference_run_id=r, candidate_run_id=a)
                for c, r, a in zip(
                    conf["condition_ids"],
                    conf["reference_run_ids"],
                    conf["candidate_run_ids"],
                    strict=True,
                )
            ][::-1]
            conf["candidate_run_ids"].reverse()
            runs.reverse()
        yield name, doc


def direct(doc):
    """Check only state equality on this otherwise complete panel."""
    starts = {run["id"]: run["initial_state_sha256"] for run in doc["runs"]}
    conf = doc["confirmation"]
    pairs = (
        [(p["reference_run_id"], p["candidate_run_id"]) for p in conf["assignments"]]
        if ("assignments" in conf)
        else list(zip(conf["reference_run_ids"], conf["candidate_run_ids"], strict=True))
    )
    pairs.append(
        tuple(conf["reproduction"][side + "_run_id"] for side in ("reference", "candidate"))
    )
    if any(starts[r] != starts[c] for r, c in pairs):
        return False
    for run in doc["runs"]:
        inputs = [row.get("state_before_sha256") for row in run["trace"]]
        states = [starts[run["id"]], *(row["state_after_sha256"] for row in run["trace"])]
        if inputs != states[:-1] or not all(re.fullmatch("[0-9a-f]{64}", s) for s in states):
            return False
    return True


def reader(doc):
    return assess_inventory(native_inventory(doc))["repair_comparison_applicable"]


def compare(root, raw=None):
    source = root / "docs/experiments/results/lift-v3/bundle.json.gz"
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("expected the exposed Lift v3 bundle")
    if (
        raw
        and hashlib.sha256((raw / "artifact-manifest.json").read_bytes()).hexdigest() != MANIFEST
    ):
        raise ValueError("expected the original execution store")
    guard = synthetic_trace_digests() if raw else None
    cases = {}
    totals = {"reader": [0] * 4, "direct": [0] * 4}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bundle.json"
        for i, (name, doc) in enumerate(panel(source)):
            case = cases[name] = {}
            for j in range(4):
                for fn in (direct, reader) if (i + j) % 2 else (reader, direct):
                    start = perf_counter_ns()
                    answer = fn(doc)
                    duration = perf_counter_ns() - start
                    if name != "coherent_edit":
                        totals[fn.__name__][j] += duration
                    if case.setdefault(fn.__name__, answer) != answer:
                        raise ValueError("unstable answer")
            if case["direct"] != (name in ("original", "explicit_reordered", "coherent_edit")):
                raise ValueError(f"direct answer disagrees with design on {name}")
            answer = assess_inventory(native_inventory(doc))
            case["rejected"] = answer["rejected"]
            if raw:
                with path.open("w") as out:
                    json.dump(doc, out, separators=(",", ":"))
                result = evaluate_bundle(path, raw, guard, [])
                case["full"] = result["decision"]
                case["reasons"] = sorted({r["code"] for r in result["reasons"]})
                case["evaluation_s"] = result["evaluation_wall_s"]
            print(name, case, file=sys.stderr, flush=True)
    return dict(
        version=__version__,
        source=SOURCE,
        manifest=MANIFEST if raw else None,
        cases=cases,
        panel_ns=totals,
        median_ns={k: median(v) for k, v in totals.items()},
    )


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
