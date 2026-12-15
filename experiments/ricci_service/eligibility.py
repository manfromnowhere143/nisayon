"""A read-only alternative to using velocity without a qualified encoder sample."""

from dataclasses import dataclass
from math import isfinite
from typing import Literal, Protocol

from nisayon.engine.contact_rules import require

from ..ricci_timing.contract import backup, vector

Readiness = Literal["ready", "late", "unknown"]
SENSORS = ("imu", "encoders", "feet", "wrists")
MAX_AGE_NS = 40_000_000
SHADOW = "ricci.input-qualification.v1"


class Measurement(Protocol):
    @property
    def acquired_s(self) -> float: ...
    @property
    def delivered_s(self) -> float: ...
    @property
    def valid(self) -> tuple[bool, ...]: ...


@dataclass(frozen=True, slots=True)
class Window:
    earliest_ns: int
    latest_ns: int
    edge_ns: int

    def __post_init__(self):
        vals = (self.earliest_ns, self.latest_ns, self.edge_ns)
        require(
            all(type(x) is int and x >= 0 for x in vals) and self.earliest_ns <= self.latest_ns,
            "invalid host window",
        )

    @property
    def status(self) -> Readiness:
        if self.latest_ns <= self.edge_ns:
            return "ready"
        if self.earliest_ns > self.edge_ns:
            return "late"
        return "unknown"


@dataclass(frozen=True, slots=True)
class Candidate:
    source: Literal["proposal", "backup"]
    required: tuple[str, ...]
    input_status: str
    readiness: Readiness
    eligible: bool
    reason: str
    torque_nm: tuple[float, ...] | None
    release_fixture: bool = False


def inputs(sample: Measurement | None, sim_release_ns: int, required: tuple[str, ...]) -> str:
    if sample is None:
        return "unknown"
    require(type(sim_release_ns) is int and sim_release_ns >= 0, "invalid simulation release")
    flags = sample.valid
    if type(flags) is not tuple or len(flags) != 4 or any(type(v) is not bool for v in flags):
        return "invalid_flags"
    times = (sample.acquired_s, sample.delivered_s)
    if not all(type(t) in (int, float) and isfinite(t) for t in times):
        return "invalid_time"
    now = sim_release_ns / 1e9
    if not 0 <= times[0] <= times[1] <= now + 1e-10:
        return "invalid_time"
    if now - times[0] > MAX_AGE_NS / 1e9 + 1e-9:
        return "stale"
    for channel in required:
        if not flags[SENSORS.index(channel)]:
            return "invalid_" + channel
    return "valid"


def qualify_backup(last, velocity, sample, sim_release_ns, ready: Window) -> Candidate:
    """Check the channel before touching its payload. Never substitute zero on loss."""
    required = ("encoders",)
    status = inputs(sample, sim_release_ns, required)
    reason = status if status != "valid" else ready.status
    torque = None
    if reason == "ready":
        vector(last)
        require(
            len(velocity) == len(last)
            and all(type(v) in (float, int) and isfinite(v) for v in velocity),
            "invalid velocity vector",
        )
        torque = tuple(backup(last, velocity))
    return Candidate("backup", required, status, ready.status, torque is not None, reason, torque)


def qualify_proposal(slot, sample, sim_release_ns, edge_ns):
    required = SENSORS[:3]
    status = inputs(sample, sim_release_ns, required)
    if slot is None:
        return Candidate("proposal", required, status, "unknown", False, "absent", None)
    reply = slot["reply"]
    validated = slot["validated"]
    timing = Window(validated, validated, edge_ns).status
    reason = timing
    if timing == "ready":
        reason = "veto" if not reply["accept"] else status
    eligible = reason == "valid"
    return Candidate(
        "proposal",
        required,
        status,
        timing,
        eligible,
        "ready" if eligible else reason,
        tuple(vector(reply["torque"])) if eligible else None,
        eligible and reply["release"],
    )
