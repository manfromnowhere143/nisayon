"""One in-flight result. Only its receiver can confirm a missed validation edge."""

from time import monotonic_ns as clock

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest

from ..ricci_timing.contract import PERIOD, job_key

ARMS = ("A", "B", "C", "D", "E")
FEEDBACK = ("B", "C", "D")


def disposition(validated, edge, accepted):
    # Deadline has precedence, as in the original receiver. The independent
    # supervisor vote (including reasons on late replies) stays in the log.
    if validated > edge:
        return "deadline"
    return "eligible" if accepted else "veto"


def receipt(key, reply_pin, validated, edge, accepted):
    return {
        "key": key,
        "reply": reply_pin,
        "validated": validated,
        "decision": disposition(validated, edge, accepted),
    }


class NumericalState:
    """Own a single checkpoint until a checked receipt consumes it.

    An exception aborts the connection. Never advance on silence or guess
    what a different worker, reset or release would have done.
    """

    def __init__(self, solver, epoch, arm):
        require(arm in ARMS, "unknown arm")
        self.solver = solver
        self.epoch = epoch
        self.arm = arm
        self.previous = -1
        self.pending = None

    def begin(self, job):
        require(self.pending is None, "feedback outstanding")
        tick = job["tick"]
        require(
            job["epoch"] == self.epoch and type(tick) is int and tick > self.previous,
            "wrong reset or release",
        )
        key = job_key(job)
        self.previous = tick
        self.pending = key, job["target"] + PERIOD
        self.snapshot = clock()
        self.saved = None
        if self.arm in FEEDBACK:
            value = self.solver.last_solution
            self.saved = None if value is None else value.copy()
        elif self.arm == "E":
            self.solver.last_solution = None
        return key

    def finish(self, message, feedback, received):
        require(self.pending is not None, "no outstanding computation")
        key, edge = self.pending
        require(message["key"] == key and message["tick"] == self.previous, "wrong proposal")
        pin = digest(message)
        decision = None
        if self.arm in FEEDBACK:
            require(isinstance(feedback, dict), "missing disposition")
            stamp = feedback.get("validated")
            require(
                type(stamp) is int and message["sent"] <= stamp <= received,
                "invalid validation time",
            )
            expected = receipt(key, pin, stamp, edge, message["accept"])
            same(feedback, expected, "inconsistent disposition")
            decision = expected["decision"]
        else:
            same(feedback, pin, "acknowledgment mismatch")
        checked = clock()
        if decision == "deadline":
            if self.arm == "C":
                self.solver.last_solution = self.saved
            elif self.arm == "D":
                self.solver.last_solution = None
        self.pending = None
        self.saved = None
        return checked
