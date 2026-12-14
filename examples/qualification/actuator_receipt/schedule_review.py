"""Reconstruct externally imposed service pairs from their measured sources."""

import gzip
import io

from examples.qualification.command_delivery.audit import _audit, check_prefix
from nisayon.engine.contact_rules import pin, require, same
from nisayon.engine.io import decode_json, digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, _read_bundle

from .audit import audit
from .plan import PERIOD, SCHEMA


def histories(folder, pins, phase_name):
    frames = {}
    for phase, indices in (("smoke", [1]), ("stall", [2, 7])):
        _, payload, sha = _read_bundle(folder / (phase + ".nisayon.zip"), schema=SCHEMA)
        same(sha, pins[phase], "different workload source")
        for index in indices:
            name = f"evidence/{index:02}."
            with gzip.GzipFile(fileobj=io.BytesIO(payload[name + "result.json.gz"])) as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
            require(len(data) <= MAX_FILE_BYTES, "oversized trace")
            request = decode_json(payload[name + "start.json"])
            result = decode_json(data)
            record = audit(request, result)
            require(
                record["task"]["ticks"] == 800
                and request["delay"] == "after"
                and request["gate"] == "receiver",
                "missing history",
            )
            trace = []
            for row in result["rows"]:
                t = row["ingress"]["start"]
                trace.append(
                    None if row["job"] is None else [row["ack"]["validated"] - t, row["reply"] - t]
                )
            frames[f"{phase}/{index}"] = (request, result["trial"], trace)
    if phase_name == "workload":
        return frames
    require(phase_name == "boundary", "undeclared intervention")
    original, baseline, trace = frames["stall/2"]
    validated, reply = trace[529]
    same([validated, reply], [59_457_333, 62_929_583], "changed bottleneck")
    ret = reply - validated
    out = {}
    for name, service in (
        ("no_return", [validated, validated]),
        ("beyond", [2 * PERIOD + 1 - ret, 2 * PERIOD + 1]),
        ("edge", [2 * PERIOD - ret, 2 * PERIOD]),
        ("timely", [PERIOD - ret, PERIOD]),
    ):
        values = trace.copy()
        values[529] = service
        out[name] = (original, baseline, values)
    return out


def manifest(bindings, run_id, frames, phase):
    slots = []
    for name, (original, _, trace) in frames.items():
        for gate in ("reply", "receiver") if phase == "workload" else ("receiver",):
            slots.append(
                {
                    key: original[key]
                    for key in ("condition", "recipe", "name", "method", "clock", "stall")
                }
                | {
                    "gate": gate,
                    "origin": name,
                    "trace": digest(trace),
                    "attempt": digest(original),
                }
            )
    return {
        "phase": phase,
        "run_id": pin(run_id),
        "bindings": bindings,
        "assignments": slots,
        "contract": "Impose all measured service pairs by release. Regenerate every trajectory."
        if phase == "workload"
        else "Replace only service at release 529 on stall/2. Regenerate every trajectory.",
    }


def verify(request, trial, frame):
    original, baseline, trace = frame
    decisions = []
    free = 0
    for k, event in enumerate(trial["events"]):
        now = k * PERIOD
        if free > now:
            same(event["duration_ns"], None, "busy sender ran a job")
            decisions.append("busy")
            continue
        require(trace[k] is not None, "unmeasured job")
        receive, reply = trace[k]
        same(event["duration_ns"], reply, "changed occupied time")
        free = now + reply
        ready = receive if request["gate"] == "receiver" else reply
        decisions.append("ready" if ready <= PERIOD else "discard")
    report = _audit(request, trial, decisions)
    # The state after the first changed proposal still uses its predecessor.
    until = len(decisions) - 1
    for k, event in enumerate(trial["events"]):
        if event["state"] != baseline["events"][k]["state"]:
            until = k
            break
    report["checked_prefix"] = check_prefix(baseline, trial, until)
    report["target"] = original["target"]
    return report
