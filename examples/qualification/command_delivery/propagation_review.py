"""Review the one-step G1 inertial intervention without importing the estimator."""

import hashlib
import math

from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.qualification.models import fields

from .audit import check_prefix
from .plan import PERIOD
from .state_review import first_difference, same_trajectory


def _triple(values):
    require(
        type(values) is list
        and len(values) == 3
        and all(type(x) is float and math.isfinite(x) for x in values),
        "invalid inertial vector",
    )
    return values


def _sample(sample, event, tick):
    fields(sample, {"raw", "gyro", "specific_force"})
    text = sample["raw"]
    same(hashlib.sha256(text.encode()).hexdigest(), event["sensor"], "wrong inertial packet")
    gyro, force = (tuple(_triple(sample[k])) for k in ("gyro", "specific_force"))
    acquired = (tick - 1) * 0.02 + 8 * 0.002
    require(
        text.startswith(f"Observation(tick={10 * tick - 2}, acquired_s={acquired}, ")
        and f", gyro={gyro}, specific_force={force}, foot_wrench=" in text,
        "inertial input differs from recorded sample",
    )
    return acquired


def _prediction(before, after, sample):
    """Independently integrate translation and apply the right rotation increment."""
    dt = after["filter_s"] - before["filter_s"]
    require(0 < dt <= 0.1, "invalid inertial interval")

    def check(actual, expected):
        require(abs(actual - expected) <= 1e-12, "inconsistent inertial prediction")

    def corrected(key, bias):
        return [x - b for x, b in zip(sample[key], before[bias], strict=True)]

    force = corrected("specific_force", "ba")
    x, y, z = (rate * dt for rate in corrected("gyro", "bg"))
    angle = math.hypot(x, y, z)
    sine = math.sin(angle) / angle if angle else 1.0
    cosine = 2 * (math.sin(angle / 2) / angle) ** 2 if angle else 0.5
    for i, row in enumerate(before["R"]):
        a = math.sumprod(row, force) - (9.81 if i == 2 else 0.0)
        v = before["v"][i]
        check(after["p"][i], before["p"][i] + dt * (v + dt * a / 2))
        check(after["v"][i], v + dt * a)

        # row * exp([omega * dt]x) via two cross products.
        def cross(r):
            u, v, w = r
            return v * z - w * y, w * x - u * z, u * y - v * x

        first = cross(row)
        second = cross(first)
        for j, value in enumerate(row):
            check(after["R"][i][j], value + sine * first[j] + cosine * second[j])


def verify_propagation(trial, proof, pair, record):
    fields(proof, {"before", "after", "current", "previous", "update_ns"})
    req = record["request"]
    op, k = req["operation"], req["late"]
    events = trial["events"]
    for name in ("skip", "filter"):
        check_prefix(pair[name], trial, k + 2)
    require(events[k + 1]["state"] == "busy", "expected skipped job")
    previous = _sample(proof["previous"], events[k], k)
    current = _sample(proof["current"], events[k + 1], k + 1)
    accepted = next(e["torque"] for e in reversed(events[:k]) if e["source"] is not None)
    before, after = proof["before"], proof["after"]
    for tick, state in [(k, before), (k + 1, after)]:
        fields(
            state,
            set(
                "last_packet filter_s warm accepted refusals p v R bg ba covariance contact reliable".split()
            ),
        )
        same(state["last_packet"], tick * 10 - 2, "unexpected last sensor tick")
        same(state["filter_s"], previous if tick == k or op == "stamp" else current, "filter time")
        same(state["warm"], pair["updated"]["switch"]["before"], "changed warm start")
        same([state["accepted"], state["refusals"]], [accepted, 2], "changed supervisor memory")
        pin(state["contact"])
        pin(state["covariance"])
        require(
            len(state["reliable"]) == 2 and all(type(x) is bool for x in state["reliable"]),
            "contact flags",
        )
        require(len(state["R"]) == 3, "rotation shape")
        for v in (state["p"], state["v"], state["bg"], state["ba"], *state["R"]):
            _triple(v)
    if op == "stamp":
        same(before | {"last_packet": after["last_packet"]}, after, "stamp changed estimator")
    elif op in ("held", "current"):
        for key in ("contact", "reliable", "ba", "bg"):
            same(before[key], after[key], "prediction changed contact memory or bias")
        require(before["covariance"] != after["covariance"], "missing covariance update")
        _prediction(before, after, proof["previous" if op == "held" else "current"])
    matches = [name for name in ("skip", "filter") if same_trajectory(trial, pair[name])]
    if op in ("stamp", "full"):
        require(("skip" if op == "stamp" else "filter") in matches, "failed trajectory control")
    elapsed = integer(proof["update_ns"], 1, record["cost"]["total_ns"] - record["policy_ns"])
    budget = 2 * PERIOD - req["prefix_ns"][-1]
    return {
        "tick": k,
        "operation": op,
        "matches": matches,
        "vs_skip": first_difference(trial, pair["skip"]),
        "vs_filter": first_difference(trial, pair["filter"]),
        "cost_ns": elapsed,
        "available_ns": budget,
        "fits": elapsed <= budget,
        "outcome": record["task"]["outcome"],
        "ticks": record["task"]["ticks"],
        "violations": record["task"]["violations"],
        "end": record["end"],
    }
