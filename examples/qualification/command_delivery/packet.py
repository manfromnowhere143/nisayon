"""A study uses ordinary .nisayon.zip membership and one bounded gzip per trial."""

import gzip
import io
import os
import tempfile
import time
from pathlib import Path

from nisayon.engine.contact_rules import integer, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.bundle import (
    MAX_FILE_BYTES,
    MAX_PAYLOAD_BYTES,
    _pack,
    _read_bundle,
    _sha,
)
from nisayon.qualification.models import fields

from . import carry, handover, landing, neighbors, observation, propagation, window
from .audit import audit, check_prefix, check_sources
from .plan import PROTOCOL, plan
from .propagation_review import verify_neighbors, verify_propagation
from .state_review import common_inputs, verify_landing, verify_observation, verify_switch

SCHEMA = PROTOCOL["schema"]

# Each follow-up binds its own driver and the preceding schedule sources.
DRIVERS = {
    "handover": (handover, "dee45d88b0ae2b41fb2d1fd15bb6e03e9c32aa2ad85d2b8884e71e06a6a1c12f"),
    "carry": (carry, "f4562ef8d64da6530d599c94a50cac7d427b1351397ee387e79aef13efbb43f0"),
    "observation": (
        observation,
        "3cee1ccde7f6e9fca6289cd73a5875c7e2daa124cb77d96c7655415264d98cd6",
    ),
    "landing": (landing, "a116389650b54607d887701d828edec4f35bb28ffd6941d99b99fbd604bdd181"),
    "propagation": (
        propagation,
        "1b98cfbc3af8dc49a051c599f41b1f332a231a568917edda85d5af99c132a198",
    ),
    "neighbors": (neighbors, "e6cc75722308ec12466d42d10234a36ae05357309287b60c8932c02e89f94e65"),
}
INTERVENTIONS = {
    "propagation": ("propagation", verify_propagation),
    "carry": ("switch", verify_switch),
    "observation": ("observation", verify_observation),
    "landing": ("landing", verify_landing),
}


def derive(payload, folder=window.FOLDER, observe=None):
    used = set()
    expanded = 0

    def fetch(name):
        nonlocal expanded
        path = "evidence/" + name + ".json"
        if name.endswith(".result"):
            path += ".gz"
        require(path in payload, "missing trial or declaration")
        used.add(path)
        data = payload[path]
        if path.endswith(".gz"):
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
        expanded += len(data)
        require(
            len(data) <= MAX_FILE_BYTES and expanded <= MAX_PAYLOAD_BYTES,
            "expanded study too large",
        )
        return decode_json(data)

    spec = fetch("plan")
    phase = spec["phase"]
    if phase in DRIVERS:
        bindings = spec["bindings"]
        sources = {"pending": "022b31a516f9645403e566991ca9e5725019add17c9e24c5dc4d8f6c66a04374"}
        driver, sha = DRIVERS[phase]
        for name, (_, prior_sha) in DRIVERS.items():
            if name == phase:
                break
            sources[name] = prior_sha
        check_sources(bindings, driver=sha, **sources)
        cases = driver.reference(folder)
        same(spec, driver.manifest(bindings, cases), "historical inputs or intervention changed")
    elif phase == "window":
        bindings = spec["bindings"]
        check_sources(
            bindings, driver="b0b09212497232259d8fd97e0c609e3b1018b4d58519d360328a29d9ad66804d"
        )
        histories = window.reference(folder)
        same(spec, window.manifest(bindings, histories), "schedule or prediction changed")
    else:
        check_sources(spec["bindings"])
        same(
            spec,
            plan(
                phase,
                spec["bindings"],
                winner=spec["winner"],
                panel=spec["panel"],
                selection=spec["selection"],
            ),
            "contract or assignment changed",
        )
    if phase == "confirm":
        require(spec["winner"] in ("last", "immediate", "dense"), "unqualified terminal solver")
    cost = fields(fetch("cost"), {"elapsed_ns"})
    elapsed = integer(cost["elapsed_ns"], 1, 10**15)
    trials = []
    group = {}
    for i, slot in enumerate(spec["assignments"]):
        request = fetch(f"{i:02}.start")
        same(
            request, {"plan": digest(spec), "index": i, **slot}, "unassigned trial or changed order"
        )
        result = fetch(f"{i:02}.result")
        if phase in INTERVENTIONS:
            field, verify = INTERVENTIONS[phase]
            proof = result.pop(field)
        if phase == "neighbors":
            proof = result.pop("propagation")
        record = audit(request, result)
        if phase == "neighbors":
            group[slot["operation"]] = (result, proof, record)
            if i % 4 == 3:
                verify_neighbors(group, cases[slot["origin"], slot["late"]])
                group.clear()
        if phase in INTERVENTIONS:
            key = (slot["origin"], slot["late"])
            record[field] = verify(result, proof, cases[key], record)
            shared = common_inputs(phase, proof, slot["late"])
            same(group.setdefault(key, shared), shared, "inconsistent inputs across paired arms")
        if phase == "window":
            window.verify(histories[slot["case"], slot["method"]], result, record)
        if phase == "handover":
            baseline = cases[slot["origin"], slot["late"]][1]
            k = slot["late"]
            record["identical_prefix"] = check_prefix(baseline, result, k)
            events = result["events"]
            first = k + slot["prefix_ns"][-1] // handover.PERIOD
            record["room_ns"] = (first + 1 - k) * handover.PERIOD - slot["prefix_ns"][-1]
            record["first_slot"] = first
            record["first_state"] = None if first >= len(events) else events[first]["state"]
            record["first_issued"] = first < len(events) and events[first]["source"] is not None
            record["first_policy_ns"] = None if first >= len(events) else events[first]["policy_ns"]
            record["wait_ns"] = sum(
                handover.PERIOD - v["budget_ns"]
                for v in events[k + 1 :]
                if v["policy_ns"] is not None
            )
            record["max_edge_age_ns"] = max(v["age_at_edge_ns"] or 0 for v in events)
        if observe is not None:
            observe(result)
        trials.append(record)
        if phase in ("fixed", "smoke"):
            group[slot["method"]] = (record, result)
            if i % (4 if phase == "fixed" else 2) == (3 if phase == "fixed" else 1):
                _, reference = group["original"]
                for method in ("last", "immediate"):
                    if method not in group:
                        continue
                    checked, other = group[method]
                    if checked["retries"]:
                        first = checked["retries"][0]
                        end = first["tick"]
                        checked["identical_prefix"] = check_prefix(reference, other, end)
                        source = reference["events"][end]
                        require(
                            source["status"] == other["events"][end]["retry"]["status"]
                            and not source["ok"],
                            "different primary decision",
                        )
                        require(
                            abs(source["normalized"] - first["before"]) <= 1e-7,
                            "different primary solve",
                        )
                    else:
                        same(
                            reference["trace"]["hashes"],
                            other["trace"]["hashes"],
                            "nontriggering change",
                        )
                        checked["identical_prefix"] = check_prefix(
                            reference, other, len(reference["events"]) - 1
                        )
                group.clear()
    require(sum(t["cost"]["total_ns"] for t in trials) <= elapsed, "impossible execution time")
    same(sorted(used), sorted(payload), "extraneous trial or receipt")
    return {"plan": spec, "elapsed_ns": elapsed, "trials": trials}


def read(path, expected, *, folder=None, observe=None):
    index, payload, actual = _read_bundle(Path(path), schema=SCHEMA)
    same(actual, expected, "wrong archive pin")
    saved = payload.pop("assessment.json")
    report = derive(payload, Path(path).parent if folder is None else folder, observe)
    same(digest(report["plan"]), index["plan_sha256"], "wrong plan pin")
    require(canonical_bytes(report) == saved, "review differs from saved report")
    return report


def export(folder, path):
    start = time.perf_counter_ns()
    path = Path(path)
    files = {}
    for file in Path(folder).iterdir():
        require(
            file.is_file() and not file.is_symlink() and file.suffix == ".json",
            "unexpected evidence",
        )
        key = "evidence/" + file.name
        raw = file.read_bytes()
        if key.endswith(".result.json"):
            files[key + ".gz"] = gzip.compress(raw, compresslevel=2, mtime=0)
        else:
            files[key] = raw
    report = derive(files, path.parent)
    files["assessment.json"] = canonical_bytes(report)
    index = {
        "schema": SCHEMA,
        "plan_sha256": digest(report["plan"]),
        "files": {k: {"sha256": _sha(v), "bytes": len(v)} for k, v in files.items()},
    }
    packed = _pack({"bundle.json": canonical_bytes(index), **files})
    pin = _sha(packed)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / "review.nisayon.zip"
        with temporary.open("xb") as stream:
            stream.write(packed)
            stream.flush()
            os.fsync(stream.fileno())
        middle = time.perf_counter_ns()
        read(temporary, pin, folder=path.parent)
        os.link(temporary, path)
    return {
        "sha256": pin,
        "bytes": len(packed),
        "export_ns": middle - start,
        "review_ns": time.perf_counter_ns() - middle,
    }
