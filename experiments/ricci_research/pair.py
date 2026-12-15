"""Two independently supported palms in a planar world, with a guided fixture."""

from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product

import mujoco
import numpy as np

from .delay import ALPHA, GAINS
from .finger import _ramp

MODES = ("solo", "stop", "nominal", "wait", "contact")
LEVELS = (MODES, (4.0, 0.5), (0, 160), (0.9, 0.35), (1000, 500))


@dataclass(frozen=True, slots=True)
class PairTrial:
    mode: str
    second_resistance_n: float
    delay_ms: int
    floor: float
    step_us: int

    def __post_init__(self):
        for value, levels in zip(asdict(self).values(), LEVELS, strict=True):
            if type(value) is not type(levels[0]) or value not in levels:
                raise ValueError("unassigned pair trial")

    @property
    def palms(self):
        return 1 if self.mode in ("solo", "stop") else 2


def assignments():
    return (PairTrial(*row) for row in product(*LEVELS))


def scene(case: PairTrial) -> str:
    bodies, motors = [], []
    for i in range(case.palms):
        direction = 1 - 2 * i
        bodies.append(f"""
        <body name="palm{i}" pos="{-direction * 0.112} 0 .036">
          <joint type="slide" axis="1 0 0"/>
          <joint type="slide" axis="0 0 1"/>
          <joint type="hinge" axis="0 1 0"/>
          <geom type="box" size=".043 .012 .007" mass=".50"/>
          <geom type="sphere" pos="-.04 0 -.030" size=".006" mass=".015"/>
          <geom type="sphere" pos=".04 0 -.030" size=".006" mass=".015"/>
          <body name="digit{i}" pos="{direction * 0.066} 0 -.030">
            <joint name="stroke{i}" type="slide" axis="{direction} 0 0" damping="2"/>
            <joint name="lift{i}" type="slide" axis="0 0 1" damping="2"/>
            <geom name="tip{i}" type="sphere" size=".006" mass=".03"/>
          </body>
        </body>""")
        motors.append(f"""
          <motor joint="stroke{i}" ctrllimited="true" ctrlrange="-6 6"/>
          <motor joint="lift{i}" ctrllimited="true" ctrlrange="-6 6"/>""")
    if case.mode == "stop":
        bodies.append('<geom name="stop" type="box" pos=".0402 0 .036" size=".006 .02 .012"/>')
    return f"""<mujoco model="two contacts">
      <option timestep="{case.step_us / 1e6}" integrator="implicitfast" solver="Newton"
              cone="elliptic" tolerance="1e-12" iterations="100"/>
      <default><geom friction=".3 .003 .0001" condim="3" solref=".004 1"
                     solimp=".98 .995 .001"/></default>
      <worldbody>
        <geom name="floor" type="plane" size="1 1 .01" priority="1" friction="{case.floor} .003 .0001"/>
        {"".join(bodies)}
        <body name="fixture">
          <joint name="slide" type="slide" axis="1 0 0" frictionloss="4" solreffriction=".004 1"/>
          <geom name="back" type="box" pos=".028 0 .036" size=".006 .015 .012" mass=".25"/>
          <body name="button" pos="-.030 0 .036">
            <joint name="return" type="slide" axis="1 0 0" stiffness="420" damping="4"/>
            <geom name="face" type="box" size=".004 .012 .012" mass=".05"/>
          </body>
        </body>
      </worldbody>
      <actuator>{"".join(motors)}</actuator>
    </mujoco>"""


def supported_scene(case: PairTrial, support: str):
    xml = scene(case)
    if support == "free":
        return xml
    if support in ("jaw", "ballast") and case.mode == "solo":
        mask = 'contype="0" conaffinity="0"'
        # Rigid yoke mass above the fixture. The pad can be disabled without changing inertia.
        yoke = f"""<geom name="beam" type="box" pos=".0761 0 .04"
                         size=".0761 .006 .003" mass=".06" {mask}/>
          <geom name="jaw" type="box" pos=".1522 0 0"
                size=".006 .02 .012" mass=".04" {mask if support == "ballast" else ""}/>"""
        return xml.replace('<body name="digit0"', yoke + '<body name="digit0"')
    if support in ("500", "3000") and case.mode in ("contact", "wait"):
        for i in range(2):
            marker = f'<body name="digit{i}"'
            xml = xml.replace(marker, f'<site name="link{i}" size=".001"/>' + marker)
        spring = f'''<tendon><spatial stiffness="{support}" damping="10" springlength=".224">
          <site site="link0"/><site site="link1"/>
          </spatial></tendon>'''
        return xml.replace("<actuator>", spring + "<actuator>")
    raise ValueError("incompatible palm support")


class Servo:
    def __init__(self, gains):
        self.kp, self.kd, self.slow = GAINS[gains]
        self.memory = [0.0, 0.0]

    def step(self, stroke, lift, q, v):
        result = []
        for i, (ref, pos, vel) in enumerate(zip((stroke, lift), q, v, strict=True)):
            error = ref - pos
            force = self.kp * error - self.kd * vel + self.slow * self.memory[i]
            self.memory[i] += ALPHA * (error - self.memory[i])
            result.append(max(-6.0, min(6.0, force)))
        return tuple(result)


def press_start(mode, ms, back_contact):
    """Only the contact arm sees the previous interval's binary back contact."""
    if mode == "contact":
        return ms >= 260 and back_contact
    return ms >= (540 if mode == "wait" else 360)


def _controls(ms, onset, partner_delay, encoders, servos):
    lift = 0.030 * (_ramp(ms - 100, 140) - _ramp(ms - 1150, 160))
    stroke = (
        0 if onset is None else 0.0156 * (_ramp(ms - onset, 120) - _ramp(ms - onset - 320, 120))
    )
    commands = servos[0].step(stroke, lift, *encoders[0])
    if len(servos) == 2:
        brace = 0.00615 * (_ramp(ms - 260 - partner_delay, 100) - _ramp(ms - 1000, 110))
        commands += servos[1].step(brace, lift, *encoders[1])
    return commands


def simulate(case: PairTrial, gains: str, *, support="free"):
    model = mujoco.MjModel.from_xml_string(supported_scene(case, support))
    data = mujoco.MjData(model)
    stride = 2000 // case.step_us
    count = 1_500_000 // case.step_us
    # Post-step positions, interval actuator forces, tip-floor flags, tip-back flag.
    rows = np.zeros((2 * count + 1, model.nq + model.nu + case.palms + 1), dtype="<f8")
    ground = model.geom("floor").id
    back = model.geom("back").id
    tips = [model.geom(f"tip{i}").id for i in range(case.palms)]
    contacts = [{ground, tip} for tip in tips] + [{back, tips[-1]}]
    pending = (0.0,) * model.nu
    servos = [Servo(gains) for _ in range(case.palms)]
    encoders = [(data.qpos[i : i + 2], data.qvel[i : i + 2]) for i in range(3, model.nq - 2, 5)]
    starts = []
    for op in range(2):
        if op:
            model.dof_frictionloss[model.joint("slide").dofadr[0]] = case.second_resistance_n
        onset = None
        for j in range(count):
            i = op * count + j
            if j % stride == 0:
                ms = j * case.step_us // 1000
                if onset is None and press_start(case.mode, ms, bool(rows[i, -1])):
                    onset = ms
                data.ctrl[:] = pending
                pending = _controls(ms, onset, op * case.delay_ms, encoders, servos)
            mujoco.mj_step(model, data)
            pairs = [set(ids) for ids in data.contact.geom]
            rows[i + 1, : model.nq] = data.qpos
            rows[i + 1, model.nq : model.nq + model.nu] = data.actuator_force
            rows[i + 1, model.nq + model.nu :] = [pair in pairs for pair in contacts]
        starts.append(onset)
    if any(data.warning.number) or abs(data.time - 3) > 1e-10:
        raise ValueError("invalid paired simulation")
    return rows, starts


def _longest(mask):
    padded = np.r_[False, mask, False].astype(int)
    changes = np.flatnonzero(np.diff(padded))
    return max(0, max((int(b - a - 1) for a, b in changes.reshape(-1, 2)), default=0))


def score(case: PairTrial, rows, starts, *, support="free"):
    n = case.palms
    nq = n * 5 + 2
    count = 1_500_000 // case.step_us
    if (
        rows.shape != (2 * count + 1, nq + n * 3 + 1)
        or not np.isfinite(rows).all()
        or np.any(rows[0])
        or len(starts) != 2
    ):
        raise ValueError("invalid record")
    operations = []
    for op in range(2):
        block = rows[op * count : (op + 1) * count + 1]
        q = block[:, :nq]
        drive = block[1:, nq : nq + 2 * n]
        floor = block[1:, nq + 2 * n : -1]
        window = 50_000 // case.step_us
        button = q[:, -1]
        dwell = _longest(button >= 0.006) * case.step_us
        travel = float(button.max())
        drift = float(np.abs(q[:, -2]).max())
        base = float(np.abs(q[:, 0 : 5 * n : 5]).max())
        pitch = float(np.abs(q[:, 2 : 5 * n : 5]).max())
        initial = bool(floor[window : 2 * window].all())
        airborne = bool((floor[6 * window : 20 * window] == 0).all())
        restored = bool(floor[-window:].all())
        clear = bool(
            np.abs(button[-window - 1 :]).max() <= 0.0005
            and np.abs(q[-window - 1 :, 3 : 5 * n : 5]).max() <= 0.001
        )
        coordinates = [i * 5 + j for i in range(n) for j in (3, 4)]
        work = np.abs(np.diff(q[:, coordinates], axis=0) * drive).sum(axis=0)
        checks = {
            "press": dwell >= 100_000,
            "stroke_limit": travel <= 0.011,
            "fixture": drift <= 0.003,
            "balance": base <= 0.005 and pitch <= 0.10,
            "clear": clear,
            "supported": initial,
            "lifted": airborne,
            "replanted": restored,
        }
        crossed = np.flatnonzero(button >= 0.006)
        contact = np.flatnonzero(block[1:, -1])
        operations.append(
            {
                "onset_ms": starts[op],
                "brace_contact_us": int(contact[0]) * case.step_us if len(contact) else None,
                "first_threshold_us": int(crossed[0]) * case.step_us if len(crossed) else None,
                "dwell_us": dwell,
                "peak_m": travel,
                "fixture_drift_m": drift,
                "palm_drift_m": base,
                "pitch_rad": pitch,
                "abs_work_j": work.tolist(),
                "checks": checks,
                "completed": all(checks.values()),
            }
        )
    return {
        "case": asdict(case),
        "operations": operations,
        "completed": all(op["completed"] for op in operations),
        "scene_sha256": sha256(supported_scene(case, support).encode()).hexdigest(),
        "trace_sha256": sha256(rows.tobytes()).hexdigest(),
    }


def acquire(case: PairTrial, gains: str):
    return score(case, *simulate(case, gains))
