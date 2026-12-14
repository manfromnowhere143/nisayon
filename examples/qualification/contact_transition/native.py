"""Ricci G1 acquisition only. The reviewer never imports this module."""

import hashlib
import importlib.util
import platform
import sys
import tempfile
import time
from collections import deque
from functools import lru_cache
from pathlib import Path

import mujoco
import numpy as np
import osqp
import scipy
from ricci_brain import episode as brain
from ricci_brain.control import smooth

from nisayon.engine.contact_rules import BRAIN, identity, require
from nisayon.engine.contact_rules import recipe as check
from nisayon.engine.io import decode_json, digest, file_digest


@lru_cache
def _controller():
    # One literal substitution on a pinned copy. Keep Brain 01 immutable.
    path = brain.HERE / "ricci_brain/control.py"
    raw = path.read_bytes()
    old = b"A[0, k + 2] = -0.42"
    if (
        hashlib.sha256(raw).hexdigest()
        != "dc151a8524b7ca82c43f0b94870df159fd01c6807175ad6ba7905f90d0dd93fa"
        or raw.count(old) != 1
    ):
        raise ValueError("unrecognized controller")
    with tempfile.TemporaryDirectory() as directory:
        variant = Path(directory) / "variant.py"
        variant.write_bytes(raw.replace(old, b"A[0, k + 2] = -self.cone"))
        spec = importlib.util.spec_from_file_location("ricci_brain.variant", variant)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

    class Service(module.WholeBodyController):
        def targets(self, *args, **kwargs):
            com, hands, feet, stance = super().targets(*args, **kwargs)
            for target in hands.values():
                target[2] += self.offset
            return com, hands, feet, stance

    return Service


def _policy(reference, recipe):
    intent = brain.TaskIntent(lift_m=recipe["lift_mm"] / 1000)
    policy = brain.Policy(reference, intent)
    controller = _controller()(reference)
    controller.offset = 0.0
    controller.cone = recipe["cone_milli"] / 1000
    policy.controller = controller
    torque, _ = controller.solve(controller.qhome, np.zeros(reference.nv), 0, intent)
    policy.supervisor.last = torque
    return policy


def acquire(assignment):
    start = time.perf_counter_ns()
    cpu = time.process_time_ns()
    recipe, condition = assignment["recipe"], assignment["condition"]
    check(recipe)
    identity(condition)
    sources = bindings()
    brain.fetch_reference()
    model, _, pose = brain.load_scene(payload_mass=condition["mass_g"] / 1000)
    for side in ("left", "right"):
        for i in range(4):
            model.geom(f"{side}_sole_{i}").friction[0] = recipe["mu_milli"] / 1000
    data, sensor, observer = (mujoco.MjData(model) for _ in range(3))
    data.qpos[:] = pose
    mujoco.mj_forward(model, data)
    rest = float(data.body("tray").xpos[2])
    reference, _ = brain.load_robot()
    policy = _policy(reference, recipe)
    pending = brain.Command(-1, tuple(policy.supervisor.last), False, "startup")
    data.ctrl[:] = pending.torque_nm
    mujoco.mj_forward(model, data)
    sensors = brain.Transducers(brain.SensorConfig(), condition["seed"])
    queue = deque()
    packet = None

    def capture():
        mujoco.mj_setState(model, observer, brain.state(model, data), brain.STATE)
        mujoco.mj_forward(model, observer)
        row = brain.measure(model, observer, rest)
        row["palms"] = [observer.site(s + "_palm").xpos.tolist() for s in ("left", "right")]
        for side in ("left", "right"):
            values = [
                float(c.friction[0])
                for c in observer.contact
                if model.geom("floor").id in (c.geom1, c.geom2)
                and any(model.geom(f"{side}_sole_{i}").id in (c.geom1, c.geom2) for i in range(4))
            ]
            require(len(set(values)) <= 1, "heterogeneous sole friction")
            row[side + "_mu"] = values[0] if values else None
        return row

    truth = [capture()]
    initial = brain.state(model, data)
    soles = [
        float(model.geom(f"{side}_sole_{i}").friction[0])
        for side in ("left", "right")
        for i in range(4)
    ]
    misses = guards = 0
    times = [start, time.perf_counter_ns()]
    commands = []
    states = []
    for tick in range(800):
        if tick in (650, 725):
            times.append(time.perf_counter_ns())
        now = tick * 0.02
        while queue and queue[0].delivered_s <= now + 1e-10:
            packet = queue.popleft()
        park = recipe["park_mm"] / 1000
        policy.controller.offset = park * smooth(now, 13, 14) + (0.03 - park) * smooth(
            now, 14.5, 15.5
        )
        command, meta = policy.step(packet, tick, now, modeled_elapsed_s=0.02)
        misses += int(meta["wall_deadline_missed"])
        guards += int(meta["guard"]["mode"] != "accepted")
        applied, pending = pending, command
        commands.append(applied.torque_nm)
        data.ctrl[:] = applied.torque_nm
        if applied.release_fixture:
            for side in ("left", "right"):
                data.eq_active[model.equality(side + "_fixture").id] = False
        for sub in range(10):
            mujoco.mj_setState(model, sensor, brain.state(model, data), brain.STATE)
            mujoco.mj_forward(model, sensor)
            queue.append(sensors.capture(model, sensor, tick * 10 + sub, now + sub * 0.002))
            mujoco.mj_step(model, data)
        truth.append(capture())
        states.append(brain.state(model, data))
        if meta["guard"]["terminate_unqualified"] or truth[-1]["pelvis"][2] < 0.45:
            break
    end = time.perf_counter_ns()
    times += [end] * (5 - len(times))
    names = ("setup_ns", "task_ns", "park_ns", "inspect_ns")
    cost = {name: times[i + 1] - times[i] for i, name in enumerate(names)}
    cost.update(
        total_ns=end - start,
        cpu_ns=time.process_time_ns() - cpu,
        guard_ticks=guards,
        terminal_repeats=policy.supervisor.repeats,
        host_misses=misses,
    )
    protocol = decode_json((brain.HERE / "protocol.json").read_bytes())
    verdict = brain.evaluate(truth[:651], protocol)
    require(sources == bindings(), "source changed during acquisition")
    return {
        "binding": digest(assignment),
        "soles": soles,
        "plane": rest,
        "end": "fall"
        if truth[-1]["pelvis"][2] < 0.45
        else "guard"
        if meta["guard"]["terminate_unqualified"]
        else "horizon",
        "rows": [_signals(row) for row in truth],
        "cost": cost,
        "native_task": verdict["completed"],
        "hashes": {
            "initial": _hash(initial),
            "states": _hash(states),
            "actions": _hash(commands),
            "reset_to_task": _hash(states[:650]),
            "task_to_park": _hash(states[650:725]),
            "park_to_inspect": _hash(states[725:]),
        },
    }


def _hash(xs):
    return hashlib.sha256(np.asarray(xs, dtype="<f8").tobytes()).hexdigest()


def _signals(r):
    return [
        r["t"],
        r["pelvis"][2],
        r["tray"][2],
        r["tray_speed"],
        r["tray_supported"],
        *r["fixtures_active"],
        r["feet"][0][0],
        r["feet"][0][2],
        *r["feet"][1][:2],
        r["torso_tilt"],
        r["joint_limit_excess"],
        r["torque_excess"],
        r["penetration"],
        r["nonfoot_floor_contact"],
        r["palms"][0][2],
        r["palms"][1][2],
        r["left_mu"],
        r["right_mu"],
    ]


def bindings():
    require(
        brain.source_identity() == brain.IMPORTED_SOURCES
        and digest(brain.IMPORTED_SOURCES) == BRAIN,
        "unrecognized Brain 01 source",
    )
    return {
        "brain": BRAIN,
        "adapter": file_digest(Path(__file__)),
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "mujoco": mujoco.__version__,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "osqp": osqp.__version__,
    }
