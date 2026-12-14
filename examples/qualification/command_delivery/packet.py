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

from . import window
from .audit import SOURCES, audit, check_prefix, check_sources
from .plan import PROTOCOL, plan

SCHEMA = PROTOCOL["schema"]


def derive(payload, folder=window.FOLDER):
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
    if phase == "window":
        bindings = spec["bindings"]
        same(
            bindings["driver"],
            "b0b09212497232259d8fd97e0c609e3b1018b4d58519d360328a29d9ad66804d",
            "different window driver",
        )
        check_sources({**bindings, "driver": SOURCES["driver"]})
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
        record = audit(request, result)
        if phase == "window":
            window.verify(histories[slot["case"], slot["method"]], result, record)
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


def read(path, expected, *, folder=None):
    index, payload, actual = _read_bundle(Path(path), schema=SCHEMA)
    same(actual, expected, "wrong archive pin")
    saved = payload.pop("assessment.json")
    report = derive(payload, Path(path).parent if folder is None else folder)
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
