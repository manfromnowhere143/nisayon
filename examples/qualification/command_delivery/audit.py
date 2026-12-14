"""Pure command, timing, numerical and physical checks on one G1 execution."""

import hashlib
import math
import struct

from examples.qualification.contact_transition.guard_review import normalized
from nisayon.engine.command_delivery import review_deliveries
from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import assess, integer, pin, require, same
from nisayon.engine.pending_delivery import review_pending
from nisayon.qualification.models import fields

from .plan import PERIOD

SOURCES = {
    "bridge": "68479be8d288ff878187eb8be02fd16366a97706f449dc328de67cfdf74d9249",
    "capture": "4c9ac5ea466125f1d6d84a95acbbf00978c6218b9e14e83c5d22df302182fbfe",
    "clock": "e5d49071094925fedb020ad7b52d8e4865d5acdfe5335b9b490a0417189bcba6",
    "driver": "b1b32183911bd28cd21b3a41e58280b82d23819c9923a6bb9f4fad7ab764dee6",
    "lock": "93e5b758f8e3b45d2240699ac65f4429f0d21f0e2aa48cbc1861264cf455b38d",
    "piqp": "0.8.1",
    "plan": "157db96be3221526edc3fd7e022ae5313f710655954f4220bf9c0c6f638a8968",
    "problem": "1dac2276837630b074f5e24b8950ab4cc1eb109216c9f8af76900079edeb307c",
}
LIMITS = (
    [88.0, 139.0, 88.0, 139.0, 50.0, 50.0] * 2
    + [88.0, 50.0, 50.0]
    + [25.0, 25.0, 25.0, 25.0, 25.0, 5.0, 5.0] * 2
)
EVENT_KEYS = set(
    "tick policy_ns duration_ns state source proposed sensor task_s solver status ok normalized retry velocity torque release".split()
)
SOLVED = ("solved", "solved inaccurate")


def check_sources(bindings, **extensions):
    validate_bindings(bindings["native"])
    same(
        {k: v for k, v in bindings.items() if k != "native"},
        {**SOURCES, **extensions},
        "different controller or execution sources",
    )


def _vector(xs):
    require(
        isinstance(xs, list)
        and len(xs) == 29
        and all(type(x) in (float, int) and math.isfinite(x) for x in xs),
        "invalid joint vector",
    )
    return xs


def _retry_rows(problem, proof, cone, event):
    """Check the fixed controller layout and connect a retry to its issued torque."""
    a, lo, hi = (problem[k] for k in ("A", "lower", "upper"))
    n = len(a)
    require(n in (104, 110, 116) and len(lo) == len(hi) == n, "wrong constraint layout")
    for row in [*a, proof["first"], proof["second"]]:
        require(
            isinstance(row, list)
            and len(row) == 59
            and all(type(x) is float and math.isfinite(x) for x in row),
            "invalid retry coefficients or point",
        )
    for lower, upper in zip(lo, hi, strict=True):
        require(
            type(upper) is float
            and math.isfinite(upper)
            and (lower is None or type(lower) is float and math.isfinite(lower) and lower <= upper),
            "invalid retry bounds",
        )
    # Stance and unactuated dynamics are equalities. Actuated dynamics
    # precede the 40 force rows and 29 acceleration rows.
    same(lo[:-98], hi[:-98], "missing dynamics equality")
    issued = event["source"] is not None
    torque = _vector(event["torque"])
    for j, limit in enumerate(LIMITS):
        k = j - 98
        require(lo[k] is not None and abs(hi[k] - lo[k] - 2 * limit) <= 1e-10, "torque span")
        if issued:
            # l = -L - bias, u = L - bias. The supervisor clips only
            # after the controller's unscaled checks on the returned point.
            raw = math.sumprod(a[k], proof["second"]) - (hi[k] + lo[k]) / 2
            require(math.isfinite(raw) and abs(raw) <= limit + 1e-3, "retry torque limit")
            expected = min(limit, max(-limit, raw))
            require(abs(expected - torque[j]) <= 1e-10, "issued torque disagrees with retry")
        axis = [0.0] * 59
        axis[6 + j] = 1.0
        k = j - 29
        require(
            a[k] == axis and lo[k] is not None and -150 <= lo[k] <= hi[k] <= 150,
            "invalid braking row",
        )

    loaded = []
    for point in range(8):
        k = 5 * point - 69
        z = 37 + 3 * point
        normal = [0.0] * 59
        normal[z] = 1.0
        require(a[k] == normal and lo[k] == 0 and hi[k] in (0, 450), "normal force row")
        loaded.append(hi[k] == 450)
        for offset in range(4):
            row = [0.0] * 59
            row[z - 2 + offset // 2] = 1.0 if offset % 2 else -1.0
            row[z] = -cone
            i = k + 1 + offset
            require(a[i] == row and lo[i] is None and hi[i] == 0, "force cone differs from recipe")
    require(
        len(set(loaded[:4])) == len(set(loaded[4:])) == 1
        and n == 104 + 6 * (int(loaded[0]) + int(loaded[4])),
        "inconsistent stance rows",
    )


def _solver(event, slot, repeats):
    status, ok, solved = event["status"], event["ok"], event["solver"]
    require(type(status) is str and type(ok) is bool and type(solved) is bool, "solver fields")
    error = event["normalized"]
    if error is not None:
        require(
            type(error) in (int, float) and math.isfinite(error) and error >= 0,
            "bad normalized error",
        )
    proof = event["retry"]
    eligible = slot["method"] == "immediate" or (slot["method"] == "last" and repeats == 2)
    dense = slot["method"] == "dense" or proof is not None
    if ok:
        good = status == "PIQP 0.8.1: Status.PIQP_SOLVED" if dense else status in SOLVED
        require(
            solved and good and error is not None and error <= 1, "unqualified numerical output"
        )
    if solved:
        require(status.startswith("PIQP 0.8.1: ") == dense, "undeclared solver")
    if proof is None:
        require(
            not (eligible and status in SOLVED and error is not None and error > 1),
            "eligible retry missing",
        )
        return None
    require(eligible and solved and event["state"] != "busy", "unexpected retry")
    fields(proof, {"problem", "first", "second", "status", "first_violation", "second_ns"})
    problem = fields(proof["problem"], {"P", "q", "warm", "A", "lower", "upper"})
    pin(problem["P"])
    pin(problem["q"])
    if problem["warm"] is not None:
        pin(problem["warm"])
    _retry_rows(problem, proof, slot["recipe"]["cone_milli"] / 1000, event)
    before, after = (normalized(problem, proof[k]) for k in ("first", "second"))
    require(
        proof["status"] in SOLVED
        and type(proof["first_violation"]) is float
        and proof["first_violation"] > 1
        and before > 1
        and math.isclose(before, proof["first_violation"], abs_tol=1e-7, rel_tol=1e-8),
        "wrong primary refusal",
    )
    require(
        error is not None
        and (after <= 1) == (error <= 1)
        and math.isclose(after, error, abs_tol=1e-7, rel_tol=1e-8),
        "wrong secondary residual",
    )
    integer(proof["second_ns"], 1, event["policy_ns"])
    return {
        "tick": event["tick"],
        "before": before,
        "after": after,
        "secondary_ns": proof["second_ns"],
        "policy_ns": event["policy_ns"],
        "issued": event["source"] is not None,
    }


def handover_clock(request, events):
    """Anchor the new schedule to a verified prefix and use absolute edges."""
    k = request["late"]
    prefix = request["prefix_ns"]
    mode = request["schedule"]
    require(len(events) > k and len(prefix) == k + 1 and prefix[k] > PERIOD, "missing anchor")
    same([e["duration_ns"] for e in events[: k + 1]], prefix, "changed historical timing")

    def triples(rows, origin=0):
        for e in rows:
            source = e["source"]
            if source is not None:
                integer(source, 0, len(events) - 1)
            yield (
                integer(e["tick"], 0, len(events) - 1) - origin,
                e["duration_ns"],
                None if source is None else source - origin,
            )

    head = review_deliveries(PERIOD, triples(events[: k + 1]))
    same(head[-1], "discard", "lost deadline anchor")
    if mode in ("skip", "timed_skip"):
        states = review_deliveries(PERIOD, triples(events))
        slots = [(state, 0 if state == "busy" else PERIOD) for state in states]
    else:
        slots = [(state, 0 if state == "busy" else PERIOD) for state in head[:-1]]
        slots.extend(review_pending(PERIOD, triples(events[k:], k)))
    first = k + prefix[-1] // PERIOD
    for i, (job, (state, budget)) in enumerate(zip(events, slots, strict=True)):
        same(job["budget_ns"], budget, "unearned command time")
        if i == 0:
            same(job["age_at_edge_ns"], None, "startup packet")
        else:
            # The pinned transducer emits every 2 ms with exactly 4 ms
            # latency and no dropout. This is the last sample at release.
            same(job["age_at_edge_ns"], PERIOD + 4_000_000, "wrong sensor age at edge")
        if i > k and state != "busy":
            if mode.startswith("timed"):
                expected = job["policy_ns"]
            elif i == first and mode != "skip":
                expected = (first + 1 - k) * PERIOD - prefix[-1] + int(mode == "beyond")
            else:
                expected = PERIOD // 2
            same(job["duration_ns"], expected, "changed service demand")
    return [s for s, _ in slots]


def audit(request, trial):
    return _audit(request, trial, None)


def _audit(request, trial, verified_schedule):
    """Share the G1 checks. Only the v1 reader derives readiness from worker time."""
    fields(trial, {"trace", "events", "states", "startup", "limits"})
    trace, events = trial["trace"], trial["events"]
    task = assess(trace, request)
    require(len(events) == len(trial["states"]) == task["ticks"], "incomplete event record")
    same(trial["limits"], LIMITS, "changed joint limits")
    for state in trial["states"]:
        pin(state)
    handover = "schedule" in request
    if verified_schedule is None:
        decisions = (
            handover_clock(request, events)
            if handover
            else review_deliveries(
                PERIOD, ((e["tick"], e["duration_ns"], e["source"]) for e in events)
            )
        )
    else:
        require(not handover and request["clock"] == "receiver", "wrong clock adapter")
        decisions = verified_schedule
    last = _vector(trial["startup"])
    applied, released = last, False
    actions = hashlib.sha256()
    retries, misses, skipped, discarded, times = [], [], [], [], []
    refusals = repeats = calls = 0
    for i, (event, decision) in enumerate(zip(events, decisions, strict=True)):
        fields(event, EVENT_KEYS | ({"age_at_edge_ns", "budget_ns"} if handover else set()))
        same(event["state"], decision, "delivery decision")
        pin(event["sensor"])
        actions.update(struct.pack("<29d", *applied))
        same(
            trace["rows"][i + 1][5:7],
            [not released] * 2,
            "release did not reach the plant at the next edge",
        )
        measured, proposed = event["policy_ns"], event["proposed"]
        if decision == "busy":
            skipped.append(i)
            same(
                [
                    measured,
                    proposed,
                    event["solver"],
                    event["ok"],
                    event["status"],
                    event["normalized"],
                ],
                [None, None, False, False, "busy", None],
                "work in a skipped slot",
            )
        else:
            integer(measured, 1, 10**14)
            times.append(measured)
            if measured > PERIOD:
                misses.append(i)
            require(
                type(proposed) is bool and (not proposed or event["ok"]), "invalid worker admission"
            )
            stall = request["stall"]
            injected = request["clock"] == "injected" and (
                stall == i or (stall == "retry" and event["retry"] is not None)
            )
            expected = measured if request["clock"] == "measured" else PERIOD + int(injected)
            if not handover and verified_schedule is None:
                same(event["duration_ns"], expected, "clock assumption changed")
            if decision == "discard":
                discarded.append(i)
        proof = _solver(event, request, repeats)
        if proof:
            retries.append(proof)
        calls += event["solver"]
        admitted = decision == "ready" and proposed
        same(event["source"], i if admitted else None, "wrong command source")
        require(type(event["release"]) is bool, "release is discrete")
        if decision == "ready":
            phase = event["task_s"]
            require(type(phase) in (int, float) and 0 <= phase <= i * 0.02 + 1e-9, "task clock")
        else:
            same(event["task_s"], None, "unavailable task clock")
        same(
            event["release"],
            bool(admitted and event["task_s"] >= 9.5),
            "unqualified fixture release",
        )
        released |= event["release"]
        issued = _vector(event["torque"])
        require(
            all(abs(x) <= lim for x, lim in zip(issued, LIMITS, strict=True)),
            "torque beyond limits",
        )
        if admitted:
            same(event["velocity"], None, "unexpected fallback input")
            repeats, last = 0, issued
        else:
            refusals += 1
            repeats += 1
            v = event["velocity"]
            if v is None:
                require(i == 0, "missing fallback velocity")
                v = [0.0] * 29
            expected = [
                min(lim, max(-lim, x - 1.5 * y))
                for x, y, lim in zip(last, _vector(v), LIMITS, strict=True)
            ]
            same(issued, expected, "changed temporary torque")
        require(repeats < 3 or i == len(events) - 1, "continued after expiry")
        applied = issued
    same(actions.hexdigest(), trace["hashes"]["actions"], "wrong applied torque history")
    costs = trace["cost"]
    same(
        [refusals, repeats, len(misses)],
        [costs["guard_ticks"], costs["terminal_repeats"], costs["host_misses"]],
        "incorrect cost accounting",
    )
    require(sum(times) <= costs["total_ns"], "impossible nested clock")
    return {
        "request": request,
        "task": task,
        "cost": costs,
        "calls": calls,
        "retries": retries,
        "host_misses": misses,
        "skips": skipped,
        "discarded": discarded,
        "peak_ns": max(times),
        "policy_ns": sum(times),
        "interventions": calls if request["method"] == "dense" else len(retries),
        "end": trace["end"],
        "hashes": trace["hashes"],
    }


def check_prefix(original, candidate, until):
    """Through job k, that job's action has not yet influenced the world."""
    count = until + 1
    require(
        len(original["events"]) >= count and len(candidate["events"]) >= count,
        "prefix exceeds trial",
    )
    same(original["startup"], candidate["startup"], "different initial torque")
    same(
        original["trace"]["hashes"]["initial"],
        candidate["trace"]["hashes"]["initial"],
        "different reset",
    )
    same(original["states"][:count], candidate["states"][:count], "integration prefix changed")
    same(
        original["trace"]["rows"][: count + 1],
        candidate["trace"]["rows"][: count + 1],
        "task prefix changed",
    )
    for i in range(count):
        a, b = original["events"][i], candidate["events"][i]
        same(a["sensor"], b["sensor"], "sensor prefix changed")
        if i < until:
            same(
                [a["source"], a["torque"], a["release"]],
                [b["source"], b["torque"], b["release"]],
                "applied prefix changed",
            )
    return count
