"""Cold review of the sensor path during the three G1 refusals."""

import gzip
import io

from examples.qualification.command_delivery.audit import LIMITS, check_prefix
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import decode_json, digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, _read_bundle
from nisayon.qualification.models import fields

from . import schedule_review
from .plan import PERIOD, SCHEMA

FIRST = 529


def design(bindings, run_id):
    from .review import FOLDER, PINS

    frame = schedule_review.histories(FOLDER, PINS, "workload")["stall/2"]
    spec = schedule_review.manifest(bindings, run_id, {"stall/2": frame}, "workload")
    reply = frame[2][FIRST][1]
    same(reply, 62_929_583, "different held interval")
    return {
        "phase": "outage",
        "bindings": bindings,
        "run_id": pin(run_id),
        "assignments": [slot for slot in spec["assignments"] if slot["gate"] == "receiver"],
        "control": PINS["workload"],
        "assignment": 3,
        "first": FIRST,
        "period_ns": PERIOD,
        "hold_ns": reply,
        "contract": "Block the proposal. Keep the original G1 supervisor. Compare local preparation and caller receipt at three absolute edges.",
    }, frame


def _pinned_trial(name, index):
    from .review import FOLDER, PINS

    _, payload, sha = _read_bundle(FOLDER / f"{name}.nisayon.zip", schema=SCHEMA)
    same(sha, PINS[name], "wrong parent checkpoint")
    with gzip.GzipFile(
        fileobj=io.BytesIO(payload[f"evidence/{index:02}.result.json.gz"])
    ) as stream:
        raw = stream.read(MAX_FILE_BYTES + 1)
    require(len(raw) <= MAX_FILE_BYTES, "oversize workload")
    return decode_json(raw)


def _profile(spans, events, begin, end):
    require(isinstance(spans, list), "missing policy intervals")
    active = [event for event in events if event["state"] != "busy"]
    wall_before, cpu_before = begin, 0
    samples = []
    for interval, event in zip(spans, active, strict=True):
        require(isinstance(interval, list) and len(interval) == 5, "invalid policy interval")
        k, start, left, right, stop = interval
        same(k, event["tick"], "wrong policy interval")
        integer(start, wall_before, end)
        integer(stop, start + 1, min(start + event["policy_ns"], end))
        integer(left, cpu_before, 2**63 - 1)
        integer(right, left, left + stop - start)
        samples.append({"release": k, "wall_ns": stop - start, "thread_ns": right - left})
        wall_before, cpu_before = stop, right
    same(samples[-1]["release"], FIRST, "missing last job")
    return {
        "calls": len(samples),
        "last": samples[-1],
        "longest": max(samples, key=lambda s: s["wall_ns"]),
        "elapsed_ns": sum(s["wall_ns"] for s in samples),
        "thread_ns": sum(s["thread_ns"] for s in samples),
        "over_period": [s for s in samples if s["wall_ns"] > PERIOD],
    }


def _path(slot, header, expected, proposal, earliest, end):
    names = {"sent", "header", "receipt", "seen"}
    fields(slot, names | ({"submitted", "proposal"} if proposal else set()))
    same(slot["header"], header, "wrong live input")
    sent = integer(slot["sent"], earliest, end)
    receipt = slot["receipt"]
    prepared = integer(receipt["prepared"], sent, end)
    validated = key = None
    if proposal:
        same(slot["proposal"], proposal, "changed proposal")
        key = digest(proposal)
        submitted = integer(slot["submitted"], sent, end)
        validated = integer(receipt["validated"], max(submitted, prepared), end)
    respond = integer(receipt["respond"], validated or prepared, end)
    same(
        receipt,
        {
            "tick": header["tick"],
            "epoch": header["epoch"],
            "command": key,
            "prepared": prepared,
            "backup": expected,
            "respond": respond,
            "validated": validated,
        },
        "different backup or acknowledgment",
    )
    return prepared, integer(slot["seen"], respond, end)


def _window(request, result, frame):
    rows, trial = result["rows"], result["trial"]
    begin, end = result["begin"], result["end"]
    serial, separate = [digest([request, name]) for name in ("serial", "separate")]
    fields(result["peers"], {serial, separate})
    pids = {integer(result["sender"], 1, 2**32)}
    for process in result["peers"].values():
        fields(process, {"pid", "cpu_ns", "count"})
        same(process["count"], FIRST + 3, "peer missed a release")
        integer(process["cpu_ns"], 1, 2**63 - 1)
        pids.add(integer(process["pid"], 1, 2**32))
    require(len(pids) == 3, "distinct processes required")
    events = trial["events"]
    require(len(rows) == 4 and len(events) == FIRST + 3, "incomplete outage")
    same(
        [event["source"] for event in events[-4:]],
        [FIRST - 1, None, None, None],
        "different refusals",
    )
    same(
        [event["state"] for event in events[-4:]],
        ["ready", "discard", "busy", "busy"],
        "wrong occupancy",
    )
    base = integer(rows[1]["serial"]["header"]["start"], begin, end)
    hold = frame[2][FIRST][1]
    release = integer(rows[1]["serial"]["submitted"], base + hold, end)
    before = _pinned_trial("stall", 2)["rows"][FIRST - 1]["ingress"]["velocity"]
    timing = []
    last_seen = local_seen = begin + result["setup_ns"]
    for k, row in enumerate(rows, FIRST - 1):
        fields(row, {"inline", "ready", "serial", "separate"})
        single, other = row["serial"], row["separate"]
        origin = base + (k - FIRST) * PERIOD if k >= FIRST else local_seen
        stamp = integer(single["header"]["start"], max(origin, local_seen), end)
        ready = integer(row["ready"], stamp, end)
        event = events[k]
        last = events[min(k, FIRST) - 1]["torque"]
        velocity = event["velocity"] if k >= FIRST else before
        require(len(velocity) == 29 and all(type(v) is float for v in velocity), "invalid velocity")
        header = {
            "tick": k,
            "sensor": event["sensor"],
            "last": last,
            "velocity": velocity,
            "start": stamp,
            "sample": [10 * k - 2, k * PERIOD - 4_000_000, k * PERIOD],
        }
        expected = [
            min(b, max(-b, u - 1.5 * v)) for u, v, b in zip(last, velocity, LIMITS, strict=True)
        ]
        same(row["inline"], expected, "different inline backup")
        if k >= FIRST:
            same(event["torque"], expected, "different simulated fallback")
        active = k <= FIRST
        primary = {**header, "epoch": serial, "active": active}
        proposal = None
        if active:
            expected_event = frame[1]["events"][k]
            same(event["sensor"], expected_event["sensor"], "intervention input changed")
            same(event["proposed"], True, "original worker did not propose")
            proposal = {
                "header": digest(primary),
                "torque": expected_event["torque"],
                "accepted": True,
                "release": expected_event["release"],
            }
        prepared, last_seen = _path(single, primary, expected, proposal, max(ready, last_seen), end)
        parallel, local_seen = _path(
            other,
            {**header, "epoch": separate, "active": False},
            expected,
            None,
            single["sent"] if active else ready,
            end,
        )
        if active:
            # Only the last two active policy calls belong to this window.
            _, start, _, _, stop = result["spans"][k - (FIRST + 1)]
            require(local_seen <= start < stop <= single["submitted"], "wrong policy order")
        if k < FIRST:
            require(last_seen <= base, "missing healthy exchange")
            origin = stamp
        else:
            require(local_seen <= release, "proposal sent before outage observations")
        timing.append(
            {
                "release": k,
                "arrival_ns": stamp - origin,
                "inline_ns": ready - origin,
                "serial_ns": prepared - origin,
                "serial_seen_ns": last_seen - origin,
                "separate_ns": parallel - origin,
                "separate_seen_ns": local_seen - origin,
            }
        )
    stale = rows[1]["inline"]
    return {
        "proposal_withheld_ns": release - base,
        "observations": timing,
        "missed_edges": {
            name: [r["release"] for r in timing[1:] if r[name + "_ns"] > PERIOD]
            for name in ("inline", "serial", "serial_seen", "separate", "separate_seen")
        },
        "stale_velocity_changed_axes": [
            sum(u != v for u, v in zip(stale, r["inline"], strict=True)) for r in rows[2:]
        ],
    }


def verify(request, result, frame):
    fields(result, {"begin", "end", "trial", "sender", "peers", "rows", "spans", "setup_ns"})
    begin = integer(result["begin"], 1, 2**63 - 1)
    end = integer(result["end"], begin + 1, 2**63 - 1)
    setup = integer(result["setup_ns"], 1, end - begin)
    trial = result["trial"]
    report = schedule_review.verify(request, trial, frame)
    old = _pinned_trial("workload", 3)
    check_prefix(old, trial, FIRST + 2)
    same(old["events"][-1]["torque"], trial["events"][-1]["torque"], "last output changed")
    same(old["trace"]["hashes"], trial["trace"]["hashes"], "different integrated history")
    require(setup + report["cost"]["total_ns"] <= end - begin, "impossible elapsed cost")
    profile = _profile(result["spans"], trial["events"], begin + setup, end)
    require(profile["thread_ns"] <= report["cost"]["cpu_ns"], "inconsistent CPU counters")
    return {
        **report,
        "outage": _window(request, result, frame),
        "profile": profile,
        "process": {"wall_ns": end - begin, "setup_ns": setup, "peers": result["peers"]},
    }
