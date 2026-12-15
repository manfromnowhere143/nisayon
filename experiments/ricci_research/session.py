"""Local, single-writer research sessions for the frozen Brain 01 software policy."""

import math
import platform
import re
from dataclasses import asdict, dataclass
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

import numpy as np
from ricci_brain import episode, model
from ricci_brain.interfaces import (
    Command,
    Observation,
    TaskIntent,
    observation_from_dict,
    valid_packet,
)
from ricci_brain.policy import Policy

from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest

PERIOD_NS = 20_000_000
MAX_STEPS = 650
SOURCE = Path(__file__)
API_SHA = file_digest(SOURCE)


@dataclass(frozen=True, slots=True)
class Reset:
    reset_id: str
    arm: str = "candidate"
    intent: TaskIntent = TaskIntent()

    def __post_init__(self):
        if type(self.reset_id) is not str or not re.fullmatch(
            r"[A-Za-z0-9_.-]{1,80}", self.reset_id
        ):
            raise ValueError("supply an explicit reset identifier")
        if type(self.arm) is not str or self.arm not in ("none", "baseline", "candidate"):
            raise ValueError("sensor-only arm required")
        if type(self.intent) is not TaskIntent or self.intent not in (
            TaskIntent(),
            TaskIntent(kind="stand"),
        ):
            raise ValueError("only the two frozen intents are supported")


@dataclass(frozen=True, slots=True)
class Release:
    previous_sha256: str
    tick: int
    observation: Observation | None
    modeled_validation_ns: int = PERIOD_NS


def _check_packet(obs, now, last):
    if obs is None:
        return
    if type(obs) is not Observation:
        raise ValueError("a typed observation is required")
    try:
        vectors = (
            obs.joint_position,
            obs.joint_velocity,
            obs.gyro,
            obs.specific_force,
            *obs.foot_wrench,
            *obs.wrist_wrench,
        )
        scalars = (obs.acquired_s, obs.delivered_s, *(v for seq in vectors for v in seq))
        if (
            not all(
                type(seq) is tuple
                for seq in (*vectors, obs.valid, obs.foot_wrench, obs.wrist_wrench)
            )
            or not all(type(x) in (int, float, np.float64) and math.isfinite(x) for x in scalars)
            or not valid_packet(obs, now)
            or (
                last is not None
                and (
                    obs.tick <= last.tick
                    or obs.acquired_s <= last.acquired_s
                    or obs.delivered_s < last.delivered_s
                )
            )
        ):
            raise ValueError("invalid, duplicate, out-of-order or future packet")
    except (TypeError, OverflowError) as error:
        raise ValueError("malformed sensor field") from error


def _check_source():
    if file_digest(SOURCE) != API_SHA or episode.source_identity() != episode.IMPORTED_SOURCES:
        raise RuntimeError("source changed, reload in a fresh process")


class _Admission:
    """Observe the input to the guard. The original supervisor makes every decision."""

    def __init__(self, supervisor):
        self.supervisor = supervisor

    @property
    def last(self):
        return self.supervisor.last

    @property
    def deadline_s(self):
        return self.supervisor.deadline_s

    def admit(self, torque, observation, now, elapsed, feasible):
        self.proposal = {"torque_nm": torque.tolist(), "feasible": bool(feasible)}
        return self.supervisor.admit(torque, observation, now, elapsed, feasible)


def _array_hash(array):
    return None if array is None else sha256(np.asarray(array, dtype="<f8").tobytes()).hexdigest()


class Session:
    """One reset. Re-enter only by replaying the entire pinned input prefix."""

    def __init__(self, reset: Reset):
        if type(reset) is not Reset:
            raise ValueError("typed reset required")
        _check_source()
        # Offline verification only. Explicit acquisition belongs to the producer.
        for item in decode_json((episode.HERE / "reference.json").read_bytes())["files"]:
            if file_digest(model.ASSETS / item["path"]) != item["sha256"]:
                raise ValueError("G1 reference asset mismatch")
        reference, _ = model.load_robot()
        self._policy = Policy(reference, reset.intent, arm=reset.arm)
        self._guard = _Admission(self._policy.supervisor)
        self._policy.supervisor = self._guard
        self._pending = Command(-1, tuple(self._guard.last), False, "startup")
        self._last = None
        self._closed = False
        self._inputs = []
        self._header = {
            "schema": "ricci.g1.session.v1",
            "reset": asdict(reset),
            "policy_sources": episode.IMPORTED_SOURCES.copy(),
            "session_sha256": API_SHA,
            "runtime": {k: version(k) for k in ("numpy", "scipy", "osqp", "mujoco")},
            "python": platform.python_version(),
            "architecture": platform.machine(),
            "robot": "unitree_g1",
            "model_revision": model.REVISION,
            "actuators": [reference.actuator(i).name for i in range(reference.nu)],
            "period_ns": PERIOD_NS,
            "deadline_ns": PERIOD_NS,
            "startup": asdict(self._pending),
            "initial_state": self.state(),
        }
        self._pin = digest(self._header)

    @property
    def header(self):
        return decode_json(canonical_bytes(self._header))

    @property
    def pin(self) -> str:
        return self._pin

    @property
    def closed(self) -> bool:
        return self._closed

    def state(self) -> dict:
        """Selected memory and numerical fingerprints, never a writable restore image."""
        p = self._policy
        f = p.filter
        return {
            "sensor_tick": p.last_tick,
            "filter_time_s": f.last,
            "phase_s": p.task_time,
            "phase_delay_s": p.phase_delay,
            "landing_confirmations": p.landing_confirmations,
            "landing_confirmed": p.landing_confirmed,
            "contact_reliable": list(f.reliable),
            "rejected": list(f.rejected),
            "action": p.action,
            "action_since_s": p.action_since,
            "trigger_count": p.bank.sustained,
            "wrist_average_sha256": _array_hash(p.bank.wrist_average),
            "covariance_sha256": _array_hash(f.P),
            "contacts_sha256": _array_hash(f.contacts),
            "warm_start_sha256": _array_hash(p.controller.last_solution),
            "anchor_sha256": _array_hash(p.controller.left_landing_anchor),
            "guard_repeats": self._guard.supervisor.repeats,
            "last_admitted_sha256": _array_hash(self._guard.last),
        }

    def step(self, release: Release) -> dict:
        if self.closed:
            raise RuntimeError("session ended, start a new reset or replay a verified prefix")
        tick = len(self._inputs)
        if (
            type(release) is not Release
            or type(release.tick) is not int
            or release.tick != tick
            or type(release.previous_sha256) is not str
            or release.previous_sha256 != self.pin
        ):
            raise ValueError("wrong release, reset, configuration or history")
        ns = release.modeled_validation_ns
        if type(ns) is not int or not 0 <= ns <= 1_000_000_000:
            raise ValueError("require integer modeled validation duration in [0, 1 s]")
        now = tick * 0.020  # preserve Brain 01 phase arithmetic
        obs = release.observation
        _check_packet(obs, now, self._last)
        frame = canonical_bytes(asdict(release))
        # A native exception may have partially advanced the estimator. Fail closed.
        self._closed = True
        issued, meta = self._policy.step(obs, tick, now, modeled_elapsed_s=ns / 1e9)
        meta.pop("policy_wall_s")
        meta.pop("wall_deadline_missed")
        meta["controller"].pop("solve_wall_s", None)
        output = {
            "release_ns": tick * PERIOD_NS,
            "deadline_ns": (tick + 1) * PERIOD_NS,
            "modeled_validation_ns": tick * PERIOD_NS + ns,
            "proposal": self._guard.proposal,
            "issued": asdict(issued),
            "scheduled_this_interval": asdict(self._pending),
            "measured_drive": None,
            "state": self.state(),
            **meta,
        }
        detached = decode_json(canonical_bytes(output))
        pin = digest({"input": decode_json(frame), "output": detached})
        self._inputs.append(frame)
        self._pending = issued
        if obs is not None:
            self._last = obs
        self._pin = pin
        self._closed = meta["guard"]["terminate_unqualified"] or len(self._inputs) >= MAX_STEPS
        return {**detached, "prefix_sha256": pin}

    def export(self) -> bytes:
        """Only causal inputs and the reset contract. Hold the expected pin separately."""
        _check_source()
        return canonical_bytes(
            {"header": self._header, "frames": [decode_json(x) for x in self._inputs]}
        )

    @classmethod
    def resume(cls, packet: bytes, *, expected_pin: str):
        if type(expected_pin) is not str or re.fullmatch(r"[0-9a-f]{64}", expected_pin) is None:
            raise ValueError("separate prefix pin required")
        if type(packet) is not bytes or len(packet) > 8_000_000:
            raise ValueError("invalid session size")
        record = decode_json(packet)
        try:
            setup = record["header"]["reset"]
            if not isinstance(record["frames"], list) or len(record["frames"]) > MAX_STEPS:
                raise ValueError("invalid frame count")
            session = cls(Reset(setup["reset_id"], setup["arm"], TaskIntent(**setup["intent"])))
            if canonical_bytes(record["header"]) != canonical_bytes(session.header):
                raise ValueError("reset, runtime or source mismatch")
            for row in record["frames"]:
                obs = row["observation"]
                if obs is not None:
                    row["observation"] = observation_from_dict(obs)
                session.step(Release(**row))
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError("invalid session fields") from error
        if session.pin != expected_pin or session.export() != packet:
            raise ValueError("prefix does not reproduce the supplied evidence")
        return session
