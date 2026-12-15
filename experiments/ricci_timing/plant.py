"""Independent simulator state. Only a delivered observation reaches a worker."""

from collections import deque
from dataclasses import asdict
from hashlib import sha256

import mujoco
from ricci_brain import episode as brain
from ricci_brain import model

from examples.qualification.contact_transition.native import _signals
from nisayon.engine.contact_rules import ROOT, require
from nisayon.engine.io import decode_json, digest, file_digest

from .contract import ASSIGNMENT, HORIZON


def check_assets():
    for item in decode_json((brain.HERE / "reference.json").read_bytes())["files"]:
        require(file_digest(model.ASSETS / item["path"]) == item["sha256"], "wrong reference asset")


class Plant:
    def __init__(self, initial):
        self.m, _, pose = model.load_scene()
        m = self.m
        self.d, self.sensor, self.observer = (mujoco.MjData(m) for _ in range(3))
        d = self.d
        d.qpos[:] = pose
        mujoco.mj_forward(m, d)
        self.plane = float(d.body("tray").xpos[2])
        d.ctrl[:] = initial
        mujoco.mj_forward(m, d)
        self.soles = [
            float(m.geom(f"{s}_sole_{i}").friction[0]) for s in ("left", "right") for i in range(4)
        ]
        self.stream = brain.Transducers(brain.SensorConfig(), ASSIGNMENT["condition"]["seed"])
        self.queue = deque()
        self.truth = [self.measure()]
        self.start = sha256(brain.state(m, d).tobytes()).hexdigest()
        self.protocol = decode_json((brain.HERE / "protocol.json").read_bytes())
        self.states = []
        self.actions = sha256()
        self.parts = [sha256() for _ in range(3)]
        self.whole = sha256()

    def measure(self):
        m, d = self.m, self.observer
        mujoco.mj_setState(m, d, brain.state(m, self.d), brain.STATE)
        mujoco.mj_forward(m, d)
        row = brain.measure(m, d, self.plane)
        row["palms"] = [d.site(s + "_palm").xpos.tolist() for s in ("left", "right")]
        floor = m.geom("floor").id
        for side in ("left", "right"):
            soles = {m.geom(f"{side}_sole_{i}").id for i in range(4)}
            mu = {
                float(c.friction[0])
                for c in d.contact
                if floor in (c.geom1, c.geom2) and (c.geom1 in soles or c.geom2 in soles)
            }
            require(len(mu) <= 1, "heterogeneous sole")
            row[side + "_mu"] = next(iter(mu), None)
        return row

    def latch(self, command):
        self.d.ctrl[:] = command["torque"]
        if command["release"]:
            for side in ("left", "right"):
                self.d.eq_active[self.m.equality(side + "_fixture").id] = False

    def observation(self, tick):
        packet = None
        while self.queue and self.queue[0].delivered_s <= tick * 0.020 + 1e-10:
            packet = self.queue.popleft()
        require((tick == 0) == (packet is None), "missing or unexpected sensor packet")
        return None if packet is None else asdict(packet)

    def advance(self, tick):
        m, d = self.m, self.d
        drive = sha256()
        self.actions.update(d.ctrl.tobytes())
        for sub in range(10):
            mujoco.mj_setState(m, self.sensor, brain.state(m, d), brain.STATE)
            mujoco.mj_forward(m, self.sensor)
            self.queue.append(
                self.stream.capture(m, self.sensor, tick * 10 + sub, tick * 0.02 + sub * 0.002)
            )
            mujoco.mj_step(m, d)
            drive.update(d.actuator_force.tobytes())
        require(not any(w.number for w in d.warning), "integration warning")
        state = brain.state(m, d).tobytes()
        self.whole.update(state)
        self.parts[int(tick >= 650) + int(tick >= 725)].update(state)
        self.states.append(sha256(state).hexdigest())
        self.truth.append(self.measure())
        return {"physics": self.states[-1], "drive": drive.hexdigest()}

    def end(self, repeats):
        if self.truth[-1]["pelvis"][2] < self.protocol["thresholds"]["fall_pelvis_height_m"]:
            return "fall"
        if repeats >= 3:
            return "guard"
        if len(self.states) == HORIZON:
            return "horizon"
        return None

    def trace(self, assignment, end, cost):
        require(self.soles == [ROOT["mu_milli"] / 1000] * 8, "sole configuration mismatch")
        return {
            "binding": digest(assignment),
            "soles": self.soles,
            "plane": self.plane,
            "end": end,
            "cost": cost,
            "rows": [_signals(row) for row in self.truth],
            "native_task": brain.evaluate(self.truth[:651], self.protocol)["completed"],
            "hashes": {
                "initial": self.start,
                "states": self.whole.hexdigest(),
                "actions": self.actions.hexdigest(),
                **{
                    k: h.hexdigest()
                    for k, h in zip(
                        ("reset_to_task", "task_to_park", "park_to_inspect"),
                        self.parts,
                        strict=True,
                    )
                },
            },
        }
