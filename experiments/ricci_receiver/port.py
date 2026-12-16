"""One destination per release. Publish a complete command before the inclusive edge."""

from math import isfinite
from numbers import Real
from threading import Lock
from time import monotonic_ns as clock

from nisayon.engine.contact_rules import pin, require, same
from nisayon.engine.io import digest

from ..ricci_service.attestation import Stamp
from ..ricci_service.eligibility import inputs
from ..ricci_timing.contract import PERIOD, backup, vector


def sample(obs):
    return Stamp(obs["tick"], obs["acquired_s"], obs["delivered_s"], tuple(obs["valid"]))


def encoder(obs, tick):
    """Forward only a valid, current encoder packet. Never read a masked velocity."""
    if tick == 0:
        require(obs is None, "unexpected startup packet")
        return None
    require(obs is not None, "no observation")
    s = sample(obs)
    require(inputs(s, tick * PERIOD, ("encoders",)) == "valid", "unusable encoders")
    same(s.tick, tick * 10 - 2, "wrong sample identity")
    require(round(s.acquired_s * 1e9) == tick * PERIOD - 4_000_000, "capture time")
    require(round(s.delivered_s * 1e9) == tick * PERIOD, "delivery time")
    velocity = obs["joint_velocity"]

    require(
        len(velocity) == 29
        and all(isinstance(x, Real) and not isinstance(x, bool) and isfinite(x) for x in velocity),
        "invalid velocity",
    )
    return [float(x) for x in velocity]


def prepare(last, velocity):
    # The first release has an explicitly provisioned startup torque.
    vector(last)
    return list(last) if velocity is None else backup(last, velocity)


def choose(tick, edge, stored, ended):
    """Pure assessment. Every value in stored is a receiver-local candidate."""

    def ready(kind):
        entry = stored.get(kind)
        return entry is not None and entry["published"] <= edge and entry["published"] <= ended

    if ready("worker"):
        return "worker", stored["worker"]["command"]
    if ready("backup"):
        return ("seed" if tick == 0 else "backup"), stored["backup"]["command"]
    return "none", None


class Port:
    """A sealed slot has no write path to the selected command or the next slot."""

    def __init__(self, tick, target, key, now=clock):
        self.tick = tick
        self.edge = target + PERIOD
        self.key = pin(key)
        self.lock = Lock()
        self.now = now
        self.stored = {}
        self.closed = None

    def offer(self, key, kind, torque, release=False):
        same(key, self.key, "wrong release")
        require(kind in ("backup", "worker"), "unknown candidate")
        require(type(release) is bool and (not release or kind == "worker"), "release without vote")
        command = dict(accept=kind == "worker", torque=list(vector(torque)), release=release)
        stamp = dict(command=command, sha=digest(command))
        with self.lock:
            require(kind not in self.stored, "duplicate candidate")
            # Record the bound after installing the candidate, still under exclusion.
            # Late arrivals remain evidence. They cannot reopen a sealed decision.
            self.stored[kind] = stamp
            stamp["published"] = self.now()
            stamp["after_close"] = self.closed is not None
            return stamp["published"]

    def close(self):
        with self.lock:
            require(self.closed is None, "already sealed")
            now = self.now()
            require(now >= self.edge, "early seal")
            self.closed = now
            usable = {k: v for k, v in self.stored.items() if not v["after_close"]}
            return choose(self.tick, self.edge, usable, now)

    def evidence(self):
        return {
            k: {n: x[n] for n in ("sha", "published", "after_close")}
            for k, x in self.stored.items()
        }
