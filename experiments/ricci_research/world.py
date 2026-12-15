"""Causal G1 continuations. Only locally running state can be copied directly."""

import copy
from collections import deque
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import mujoco
from ricci_brain import episode, model
from ricci_brain.evaluation import evaluate, measure
from ricci_brain.sensing import SensorConfig, Transducers

from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest

from .g1 import SCENARIOS
from .session import MAX_STEPS, PERIOD_NS, Release, Reset, Session

SOURCE = Path(__file__)
WORLD_SHA = file_digest(SOURCE)


def _bytes_hash(array):
    return sha256(array.tobytes()).hexdigest()


class World:
    """One simulation writer, one policy, no future measurements or hardware transport."""

    def __init__(self, scenario: str):
        if type(scenario) is not str or scenario not in SCENARIOS:
            raise ValueError("unknown experiment")
        self._scenario = scenario
        self._session = Session(Reset(scenario))
        self._protocol = decode_json((episode.HERE / "protocol.json").read_bytes())
        m, _, initial = model.load_scene()
        self._model = m
        self._data = d = mujoco.MjData(m)
        self._sensor = mujoco.MjData(m)
        self._observer = mujoco.MjData(m)
        self._stream = Transducers(SensorConfig(), 11)
        self._queue = deque()
        self._changes = {}
        self._rows = []
        self._failed = False
        self._end = None
        d.qpos[:] = initial
        mujoco.mj_forward(m, d)
        self._rest = float(d.body("tray").xpos[2])
        d.ctrl[:] = self._session.header["startup"]["torque_nm"]
        mujoco.mj_forward(m, d)
        self._truth = [self._measurement()]

    def _measurement(self):
        m, d = self._model, self._observer
        mujoco.mj_setState(m, d, self.integration(), episode.STATE)
        mujoco.mj_forward(m, d)
        return measure(m, d, self._rest)

    def integration(self):
        return episode.state(self._model, self._data)

    @property
    def tick(self):
        return len(self._rows)

    @property
    def ended(self):
        return self._end is not None

    @property
    def measurements(self):
        return copy.deepcopy(self._truth)

    @property
    def timeline(self):
        return copy.deepcopy(self._rows)

    def step(self, *, validation_ns: int | None = None):
        """Advance the plant for one period, returning the pre-integration policy readout."""
        if self._failed or self.ended:
            raise RuntimeError("world ended or an update was interrupted")
        if validation_ns is not None and (
            type(validation_ns) is not int or not 0 <= validation_ns <= 1_000_000_000
        ):
            raise ValueError("invalid modeled validation duration")
        tick = self.tick
        now = tick * 0.02
        ns = 30_000_000 if self._scenario == "deadline" and 4.5 <= now < 4.62 else PERIOD_NS
        self._failed = True
        if validation_ns is not None and validation_ns != ns:
            self._changes[str(tick)] = ns = validation_ns
        obs = None
        while self._queue and self._queue[0].delivered_s <= now + 1e-10:
            obs = self._queue.popleft()
        result = self._session.step(Release(self._session.pin, tick, obs, ns))
        scheduled = result["scheduled_this_interval"]
        m, d = self._model, self._data
        d.ctrl[:] = scheduled["torque_nm"]
        if self._scenario == "compound" and now >= 4.5:
            for i in range(4):
                m.geom(f"right_sole_{i}").friction[0] = 0.04
            d.eq_active[m.equality("payload_lock").id] = False
        if scheduled["release_fixture"]:
            for side in ("left", "right"):
                d.eq_active[m.equality(side + "_fixture").id] = False
        drive = sha256()
        for sub in range(10):
            mujoco.mj_setState(m, self._sensor, self.integration(), episode.STATE)
            mujoco.mj_forward(m, self._sensor)
            packet = self._stream.capture(m, self._sensor, tick * 10 + sub, now + sub * 0.002)
            self._queue.append(packet)
            mujoco.mj_step(m, d)
            drive.update(d.actuator_force.tobytes())
        if any(d.warning.number):
            raise ValueError("native warning during integration")
        truth = self._measurement()
        self._truth.append(truth)
        self._rows.append(
            {
                "observation": digest(None if obs is None else asdict(obs)),
                "proposal": digest(result["proposal"]),
                "admission": digest(result["guard"]),
                "issued": digest(result["issued"]),
                "scheduled": digest(scheduled),
                "drive": drive.hexdigest(),
                "physics": _bytes_hash(self.integration()),
                "measurement": digest(truth),
                "policy_prefix": self._session.pin,
            }
        )
        if result["guard"]["terminate_unqualified"]:
            self._end = "protective_continuation_exhausted"
        elif truth["pelvis"][2] < self._protocol["thresholds"]["fall_pelvis_height_m"]:
            self._end = "fall"
        elif self.tick == MAX_STEPS:
            self._end = "horizon"
        self._failed = False
        return result

    def advance(self, until=MAX_STEPS):
        if type(until) is not int or not self.tick <= until <= MAX_STEPS:
            raise ValueError("invalid release boundary")
        while not self.ended and self.tick < until:
            self.step()
        return self

    def outcome(self):
        if not self.ended:
            raise ValueError("unfinished world")
        return {"execution_end": self._end, **evaluate(self._truth, self._protocol)}

    def _native_groups(self):
        policy = self._session._policy
        return (
            (self._model, (self._data, self._observer, self._sensor)),
            (
                policy.controller.m,
                (policy.controller.d, policy.controller.future, policy.filter.data),
            ),
        )

    def _memory(self):
        policy = self._session._policy
        f = policy.filter
        return digest(
            {
                "decision_state": self._session.state(),
                "pending": asdict(self._session._pending),
                "filter": [_bytes_hash(x) for x in (f.p, f.v, f.R, f.bg, f.ba)],
                "initialized": f.initialized,
                "solver_states": [
                    _bytes_hash(episode.state(m, d))
                    for m, group in self._native_groups()
                    for d in group
                ],
            }
        )

    def checkpoint(self) -> bytes:
        """An exact reset recipe with boundary witnesses, never executable state."""
        if self._failed or self.ended or file_digest(SOURCE) != WORLD_SHA:
            raise RuntimeError("checkpoint requires a live stable boundary")
        return canonical_bytes(
            {
                "schema": "ricci.g1.continuation.v1",
                "world_sha256": WORLD_SHA,
                "scenario": self._scenario,
                "tick": self.tick,
                "changes_ns": self._changes,
                "inputs": sha256(self._session.export()).hexdigest(),
                "policy_prefix": self._session.pin,
                "memory": self._memory(),
                "plant": _bytes_hash(self.integration()),
                "friction": _bytes_hash(self._model.geom_friction),
                "queue": digest([asdict(obs) for obs in self._queue]),
                "generator": digest(self._stream.rng.bit_generator.state),
                "measurements": digest(self._truth),
                "history": digest(self._rows),
            }
        )

    @classmethod
    def restore(cls, recipe: bytes, *, expected_sha256: str):
        if (
            type(recipe) is not bytes
            or len(recipe) > 32_768
            or type(expected_sha256) is not str
            or sha256(recipe).hexdigest() != expected_sha256
        ):
            raise ValueError("checkpoint length or digest mismatch")
        spec = decode_json(recipe)
        try:
            if (
                spec["schema"] != "ricci.g1.continuation.v1"
                or spec["world_sha256"] != WORLD_SHA
                or type(spec["tick"]) is not int
                or not 0 <= spec["tick"] < MAX_STEPS
                or not isinstance(spec["changes_ns"], dict)
            ):
                raise ValueError("unsupported checkpoint")
            world = cls(spec["scenario"])
            for tick in range(spec["tick"]):
                if world.ended:
                    raise ValueError("history continues past termination")
                world.step(validation_ns=spec["changes_ns"].get(str(tick)))
        except (KeyError, TypeError) as error:
            raise ValueError("invalid checkpoint fields") from error
        if world.ended or world.checkpoint() != recipe:
            raise ValueError("boundary did not reproduce")
        return world

    def fork(self):
        """Clone only this trusted in-process world. Fall back to restore on another host."""
        recipe = self.checkpoint()
        # Plain deepcopy can give each MjData a different model object. Preserve
        # exactly two model owners, and keep all six integration states separate.
        memo = {}
        for source, group in self._native_groups():
            target = copy.copy(source)
            memo[id(source)] = target
            for data in group:
                if data.model is not source:
                    raise RuntimeError("inconsistent native model binding")
                clone = mujoco.MjData(target)
                mujoco.mj_setState(target, clone, episode.state(source, data), episode.STATE)
                memo[id(data)] = clone
        child = copy.deepcopy(self, memo)
        if (
            child.checkpoint() != recipe
            or child._model is self._model
            or child._data is self._data
            or child._stream.rng is self._stream.rng
            or child._session._policy.supervisor is not child._session._guard
        ):
            raise RuntimeError("copy mismatch")
        return child
