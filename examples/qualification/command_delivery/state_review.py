"""Controlled G1 state interventions, from the common prefix to the next contact."""

import hashlib
import math
import struct

from nisayon.engine.contact_rules import integer, require, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from .audit import check_prefix
from .plan import PERIOD


def verify_switch(trial, proof, pair, record):
    """Verify the common history, controlled state selection and two endpoints."""
    fields(
        proof,
        {
            "before",
            "after",
            "selected",
            "packet_ticks",
            "selected_tick",
            "sensors",
            "commands",
            "shadow_ns",
        },
    )
    req = record["request"]
    j = req["late"] + 1
    old = not req["other_updated"]
    warm = req["warm_updated"]
    events = trial["events"]
    for label in ("skip", "beyond"):
        check_prefix(pair[label], trial, j + 1)
    require(
        events[j]["state"] == "discard"
        and events[j]["source"] is None
        and events[j]["ok"]
        and not events[j]["release"],
        "missing discarded update",
    )
    same(proof["sensors"], digest([x["sensor"] for x in events[:j]]), "shadow inputs changed")
    torque = hashlib.sha256()
    for event in events[: j + 1]:
        torque.update(struct.pack("<29d", *event["torque"]))
    same(proof["commands"], torque.hexdigest(), "shadow command changed")
    # Ten integration steps between releases and a two-step sensor delay.
    ticks = [10 * (j - 1) - 2, 10 * j - 2]
    same(proof["packet_ticks"], ticks, "wrong observation history")
    same(proof["selected_tick"], ticks[0 if old else 1], "wrong policy state")
    for name in ("before", "after"):
        point = proof[name]
        require(
            isinstance(point, list)
            and len(point) == 59
            and all(type(x) is float and math.isfinite(x) for x in point),
            "invalid primal point",
        )
    same(proof["selected"], proof["after" if warm else "before"], "wrong primal point")
    shadow = integer(proof["shadow_ns"], 1, record["cost"]["total_ns"] - record["policy_ns"])
    matching = []
    differences = {}
    for name in ("skip", "beyond"):
        ref = pair[name]
        differences[name] = {
            "torque": next(
                (
                    i
                    for i, (a, b) in enumerate(zip(events, ref["events"], strict=False))
                    if a["torque"] != b["torque"]
                ),
                None,
            ),
            "state": next(
                (
                    i
                    for i, (a, b) in enumerate(zip(trial["states"], ref["states"], strict=False))
                    if a != b
                ),
                None,
            ),
        }
        if record["hashes"] == ref["trace"]["hashes"]:
            require(same_trajectory(trial, ref), "different endpoint signals")
            matching.append(name)
    if req["other_updated"] == warm:
        require(("beyond" if warm else "skip") in matching, "unreproduced control")
    return {
        "tick": req["late"],
        "other_updated": not old,
        "warm_updated": warm,
        "observation": proof["selected_tick"],
        "shadow_ns": shadow,
        "warm_changed": proof["before"] != proof["after"],
        "matches": matching,
        "differences": differences,
        "outcome": record["task"]["outcome"],
        "end": record["end"],
        "ticks": record["task"]["ticks"],
        "violations": record["task"]["violations"],
    }


def verify_observation(trial, proof, pair, record):
    """Test the full-trajectory prediction independently of the time available."""
    fields(proof, {"before", "after", "sensor", "update_ns"})
    req = record["request"]
    k = req["late"]
    j = k + 1
    update = req["filter_update"]
    events = trial["events"]
    check_prefix(pair["skip"], trial, j + 1)
    check_prefix(pair["updated"], trial, j + 1)
    require(events[j]["state"] == "busy" and events[j]["source"] is None, "not a skipped command")
    same(proof["sensor"], events[j]["sensor"], "different observation")
    accepted = next(e["torque"] for e in reversed(events[:k]) if e["source"] is not None)
    for name, step in (("before", k), ("after", j)):
        snapshot = fields(proof[name], {"last_packet", "filter_s", "warm", "accepted", "refusals"})
        same(snapshot["last_packet"], step * 10 - 2, "wrong packet index")
        at = j if name == "after" and update else k
        same(snapshot["filter_s"], (at - 1) * 0.02 + 8 * 0.002, "wrong filter time")
        same(snapshot["warm"], pair["updated"]["switch"]["before"], "solver point changed")
        same(snapshot["refusals"], 2, "replaced supervisor memory")
        same(snapshot["accepted"], accepted, "replaced accepted torque")
    duration = integer(proof["update_ns"], 1, record["cost"]["total_ns"] - record["policy_ns"])
    room = 2 * PERIOD - req["prefix_ns"][-1]
    expected = pair["updated" if update else "skip"]

    return {
        "tick": k,
        "update": update,
        "matches_prediction": same_trajectory(trial, expected),
        "cost_ns": duration,
        "available_ns": room,
        "fits": duration <= room,
        "outcome": record["task"]["outcome"],
        "end": record["end"],
        "ticks": record["task"]["ticks"],
        "violations": record["task"]["violations"],
    }


def same_trajectory(trial, expected):
    def signals(trace):
        return [(e["sensor"], e["source"], e["torque"], e["release"]) for e in trace["events"]]

    return (
        trial["states"] == expected["states"]
        and signals(trial) == signals(expected)
        and all(
            trial["trace"][key] == expected["trace"][key]
            for key in ("rows", "end", "plane", "native_task", "hashes", "soles")
        )
    )


def _snapshot(item, tick):
    fields(item, {"tick", "phase", "delay", "force", "reliable", "count", "confirmed", "anchor"})
    same(item["tick"], tick * 10 - 2, "wrong landing input")
    for key in ("force", "delay", "phase"):
        require(type(item[key]) is float and math.isfinite(item[key]), "invalid touchdown signal")
    require(
        0 <= item["delay"] <= tick * 0.02 and type(item["reliable"]) is bool,
        "invalid support flag or delay",
    )
    n = integer(item["count"], 0, 3)
    same(item["confirmed"], n == 3, "wrong touchdown count")
    anchor = item["anchor"]
    if n == 3:
        require(
            isinstance(anchor, list)
            and len(anchor) == 3
            and all(type(x) is float and math.isfinite(x) for x in anchor),
            "invalid touchdown coordinates",
        )
    else:
        same(anchor, None, "unconfirmed touchdown anchor")
    return item


def _advance(previous, current, tick, defer):
    now = tick * 0.02
    delay = previous["delay"]
    count = previous["count"]
    if now - delay >= 5.98 and not previous["confirmed"]:
        count = count + 1 if current["reliable"] and current["force"] > 20 else 0
        if count < 3:
            delay = max(delay, now - 5.98)
    # The phase for this sample was computed before a diagnostic deferral.
    same(current["phase"], now - delay, "wrong task phase")
    if defer:
        delay, count = previous["delay"], previous["count"]
    same([current["delay"], current["count"]], [delay, count], "wrong support progression")
    if previous["confirmed"]:
        same(current["anchor"], previous["anchor"], "moved confirmed reference")


def first_difference(a, b):
    for i, (x, y) in enumerate(zip(a["events"], b["events"], strict=False)):
        if x["torque"] != y["torque"]:
            return {
                "job": i,
                "max_nm": max(abs(s - t) for s, t in zip(x["torque"], y["torque"], strict=True)),
                "same_sensor": x["sensor"] == y["sensor"],
                "first_state": next(
                    (
                        k
                        for k, (p, q) in enumerate(zip(a["states"], b["states"], strict=False))
                        if p != q
                    ),
                    None,
                ),
            }
    return None


def verify_landing(trial, proof, pair, record):
    req = record["request"]
    k = req["late"]
    j = k + 1
    fields(proof, {str(k), str(j), str(j + 1), "warm", "update_ns"})
    same(proof["warm"], pair["updated"]["switch"]["before"], "changed warm start")
    require(trial["events"][j]["state"] == "busy", "landing interval has a command job")
    check_prefix(pair["filter"], trial, j + 1)
    check_prefix(pair["updated"], trial, j + 1)
    steps = [_snapshot(proof[str(i)], i) for i in (k, j, j + 1)]
    old, mid, new = steps
    same(old["phase"], k * 0.02 - old["delay"], "wrong incoming phase")
    _advance(old, mid, j, req["defer"])
    _advance(mid, new, j + 1, False)
    same(new["phase"], trial["events"][j + 1]["task_s"], "different command clock")
    duration = integer(proof["update_ns"], 1, record["cost"]["total_ns"] - record["policy_ns"])
    room = 2 * PERIOD - req["prefix_ns"][-1]
    expected = pair["filter" if req["defer"] else "updated"]
    return {
        "tick": k,
        "defer": req["defer"],
        "matches_prediction": same_trajectory(trial, expected),
        "cost_ns": duration,
        "available_ns": room,
        "fits": duration <= room,
        "support_count": [s["count"] for s in steps],
        "anchor_m": new["anchor"],
        "first_confirmed_in_window": next(
            (i + k for i, s in enumerate(steps) if s["confirmed"]), None
        ),
        "vs_skip": first_difference(trial, pair["skip"]),
        "vs_filter": first_difference(trial, pair["filter"]),
        "outcome": record["task"]["outcome"],
        "end": record["end"],
        "ticks": record["task"]["ticks"],
        "violations": record["task"]["violations"],
    }


def common_inputs(phase, proof, tick):
    """Quantities observed before the choice or unaffected by the intervention."""
    if phase == "carry":
        return [proof["before"], proof["after"]]
    if phase == "observation":
        return proof["before"]
    if phase == "propagation":
        return [proof["before"], proof["previous"], proof["current"]]
    if phase == "landing":
        # Restoring landing memory changes neither the filter nor the input
        # before the first different command can reach the plant.
        return [proof[str(tick)]] + [
            [proof[str(k)][field] for field in ("force", "reliable")] for k in (tick + 1, tick + 2)
        ]
    raise ValueError("unknown state intervention")
