"""Exposed G1 resets and one prospective timing intervention."""

from examples.qualification.command_delivery.plan import CASES, PERIOD, PROTOCOL
from nisayon.engine.contact_rules import pin, require
from nisayon.engine.io import digest

SCHEMA = "nisayon.g1.receiver.v1"
HOLD_NS = 23_000_000
DRIFT_PPB = 100_000
ANCHORS = ((1, 313), (2, 332))


def plan(phase, bindings, run_id):
    require(phase in ("smoke", "natural", "stall"), "unknown frame")
    assignments = []

    def add(index, target, delay, gate):
        assignments.append(
            {
                **CASES[index],
                "method": "last",
                "clock": "receiver",
                "stall": None,
                "target": target,
                "delay": delay,
                "gate": gate,
            }
        )

    if phase == "natural":
        for i in range(len(CASES)):
            add(i, None, "none", "receiver")
    elif phase == "smoke":
        add(2, 332, "before", "receiver")
        add(2, 332, "after", "receiver")
    else:
        for i, k in ANCHORS:
            for side in ("before", "after"):
                gates = (
                    ("reply", "receiver")
                    if (i == 1) == (side == "before")
                    else ("receiver", "reply")
                )
                for gate in gates:
                    add(i, k, side, gate)
    return {
        "run_id": pin(run_id),
        "phase": phase,
        "bindings": bindings,
        "assignments": assignments,
        "contract": digest(
            {
                "precedent": PROTOCOL,
                "edge_ns": PERIOD,
                "hold_ns": HOLD_NS,
                "clock": "all measured in natural, measured only at target in stall and smoke",
                "availability": "skip through sender reply, no queue",
                "sensitivity_ppb": DRIFT_PPB,
                "scope": "software receiver, simulated tray task on exposed resets, no promotion",
            }
        ),
    }
