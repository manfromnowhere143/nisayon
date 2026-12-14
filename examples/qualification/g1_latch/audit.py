"""Reconstruct scheduled commands and compare the joint drive at every native step."""

import hashlib
import struct

from examples.qualification.command_delivery.audit import _audit, _vector, check_prefix
from nisayon.engine.actuation import loss_moments, review_actuation
from nisayon.engine.contact_rules import integer, require, same
from nisayon.engine.identifiability import minimum_decision_probe_plan
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from .plan import STEP, N

# Fixed independently of the follow-up acquisition modules.
SELECTED = (15, 16, 17, 18)
FACTORS = (2, 4)
PERIOD = N * STEP
VECTOR = struct.Struct("<29d")


def _decisions(events, trace):
    free = 0
    for k, event in enumerate(events):
        start = k * PERIOD
        if start < free:
            same(event["duration_ns"], None, "occupied sender reported service")
            yield "busy"
            continue
        require(trace[k] is not None, "job lacks a service measurement")
        check, reply = trace[k]
        same(event["duration_ns"], reply, "wrong service cost")
        free = start + reply
        yield "ready" if check <= PERIOD else "discard"


def _applied(request, result, partial_ppm):
    # Rebuild the complete integration stream. The simulator adapter records
    # changes in the actual drive, including switches within one hold.
    trial, runs = result["trial"], result["runs"]
    events = trial["events"]
    count = N * len(events)
    same(result["count"], count, "incomplete integration")
    same(result["dofs"], list(range(6, 35)), "different joint map")
    require(isinstance(runs, list) and 0 < len(runs) <= count, "invalid run count")
    cursor = 0
    previous = None
    series = hashlib.sha256()
    drive = hashlib.sha256()
    interval = request["interval"]
    window = []
    missing = []
    for k in range(len(events)):
        # The command returned on the last call has no following interval.
        control = trial["startup"] if k == 0 else events[k - 1]["torque"]
        command = VECTOR.pack(*_vector(control))
        for sub in range(N):
            step = N * k + sub
            if cursor < len(runs) and runs[cursor][0] == step:
                pos, values = runs[cursor]
                integer(pos, step, step)
                effect = VECTOR.pack(*_vector(values))
                require(effect != previous, "redundant force run")
                previous = effect
                cursor += 1
            require(previous is not None, "missing initial drive")
            start = step * STEP
            off = 0
            if k == interval:
                require(any(control), "zero request cannot distinguish disabled drive")
                off = int(not any(values))
                if off:
                    missing.append(sub)
                window.append([start, start + STEP, off, control, values])
            # Equality here is specific to the verified direct motors.
            expected = [0.0] * 29 if off else control
            if partial_ppm is not None and k == interval:
                gain = 1 - partial_ppm[sub] / 1_000_000
                expected = [v * gain for v in control]
            require(values == expected, "unmodeled actuation")
            series.update(struct.pack("<qqB", start, start + STEP, off))
            series.update(command)
            series.update(previous)
            drive.update(previous)
    require(cursor == len(runs), "unconsumed or unordered drive changes")
    same(window, result["window"], "different substep observations")
    same(missing, request["disabled"], "observed drive differs from intervention")
    same(series.hexdigest(), result["series"], "step record differs from capture")
    return {
        "steps": count,
        "drive": drive.hexdigest(),
        "control": digest(window[0][3]),
        "lost": missing,
        "moments": list(loss_moments(tuple(missing))),
    }


def _check_resolution(request, result, application):
    # Both the requested torque and measured effect are held through
    # every fine step. Derive times from the frozen grid, not a reported dt.
    factor = request["subdivisions"]
    require(factor in FACTORS, "unknown integration factor")
    dt = STEP // factor
    start = request["interval"] * PERIOD
    fine = []
    for i in range(N * factor):
        fine.append([start + i * dt, start + (i + 1) * dt, *result["window"][i // factor][2:]])
    same(result["fine"], fine, "incorrect fine integration")
    application["grid_steps"] = application["steps"]
    application["steps"] += N * (factor - 1)
    application["fine_step_ns"] = dt
    application["fine_sha256"] = digest(fine)


def verify(request, result, frame, parent, *, partial_ppm=None):
    # The original reader supplies no loss profile and keeps the binary
    # rule. Only the separately enrolled partial-drive comparison uses this.
    if partial_ppm is not None:
        require(
            not request["disabled"] and len(partial_ppm) == N and any(partial_ppm),
            "invalid partial intervention",
        )
        for amount in partial_ppm:
            integer(amount, 0, 999_999)
    refined = "subdivisions" in request
    keys = {"trial", "count", "series", "dofs", "runs", "window"}
    fields(result, keys | {"fine"} if refined else keys)
    trial = result["trial"]
    events = trial["events"]
    k = request["interval"]
    require(k < len(events) <= 800, "did not reach assigned interval")
    report = _audit(request, trial, list(_decisions(events, frame[2])))
    unchanged = not refined and not request["disabled"] and partial_ppm is None
    until = 799 if unchanged else k
    # Interval k is the first potentially changed integration. The sensor
    # and command at k were both produced before that integration.
    check_prefix(parent, trial, until - 1)
    for j in (until - 1, until):
        for key in ("source", "torque", "release", "sensor", "state"):
            same(parent["events"][j][key], events[j][key], "changed pre-intervention control")
    if unchanged:
        same(trial["states"], parent["states"], "intact control states changed")
        same(trial["trace"]["rows"], parent["trace"]["rows"], "intact control signals changed")
        same(trial["trace"]["hashes"], parent["trace"]["hashes"], "intact control changed")
        same(report["task"]["outcome"], "supported", "intact control failed")
    application = _applied(request, result, partial_ppm)
    if refined:
        _check_resolution(request, result, application)
    return {
        "application": application,
        "task": report["task"],
        "cost": report["cost"],
        "hashes": report["hashes"],
        "end": report["end"],
        "host_misses": report["host_misses"],
        "skips": report["skips"],
        "retries": report["retries"],
        "state_after_interval": trial["states"][k],
    }


def _separate(left, right, labels):
    probes = [
        {
            "id": str(i),
            "cost": 1,
            "predictions": {"left": [int(i in left)], "right": [int(i in right)]},
        }
        for i in range(1, N - 1)
    ]
    choice = minimum_decision_probe_plan(
        ["left", "right"],
        probes,
        decision_labels={"left": labels[0], "right": labels[1]},
        error_bound=0,
    )
    return choice["total_cost"]


def compare(trials, *, intact=True):
    baseline = trials[0]["application"]["control"]
    pairs = []
    common = set(range(1, N - 1))
    for i in range(int(intact), len(trials), 2):
        a, b = trials[i : i + 2]
        x, y = a["application"], b["application"]
        same(x["moments"], y["moments"], "different aggregate")
        same(x["control"], y["control"], "different held command")
        if intact:
            same(x["control"], baseline, "different control from intact trial")
        left, right = tuple(x["lost"]), tuple(y["lost"])
        outcomes = (a["task"]["outcome"], b["task"]["outcome"])
        table = {left: outcomes[0], right: outcomes[1]}
        # The endpoint samples and moments, without the intervention name.
        observations = [False] + [None] * (N - 2) + [False]
        result = review_actuation(observations, moments=tuple(x["moments"]), outcomes=table)
        require(set(result.possible) == {left, right} and len(table) == 2, "incomplete alias class")
        distinct = set(left) ^ set(right)
        common.intersection_update(distinct)
        pairs.append(
            {
                "indices": [i, i + 1],
                "losses": [list(left), list(right)],
                "moments": x["moments"],
                "outcomes": list(outcomes),
                "consensus": result.outcome,
                "same_next_state": a["state_after_interval"] == b["state_after_interval"],
                "separating_steps": sorted(distinct),
                "minimum_samples_for_labels": _separate(left, right, outcomes),
            }
        )
    return {"pairs": pairs, "single_step_for_all_masks": sorted(common)}


def compare_resolutions(trials):
    groups = []
    width = 1 + len(SELECTED)
    for offset in range(0, len(trials), width):
        section = compare(trials[offset : offset + width])
        for pair in section["pairs"]:
            pair["indices"] = [offset + i for i in pair["indices"]]
        groups.append(section)
    same(len(groups), len(FACTORS), "missing resolution")
    same(
        groups[0]["single_step_for_all_masks"],
        groups[1]["single_step_for_all_masks"],
        "different loss families",
    )
    return {
        "pairs": [p for section in groups for p in section["pairs"]],
        "single_step_for_all_masks": groups[0]["single_step_for_all_masks"],
    }
