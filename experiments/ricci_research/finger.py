"""Supported contact probe. The plant owns geometry, contact and evaluation state."""

from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from math import cos, pi
from pathlib import Path
from typing import NamedTuple

import mujoco
import numpy as np

from nisayon.engine.io import digest

LENGTHS = (60, 70, 80)
JOBS = {"retain": (60, 420), "add": (80, 180)}
OFFSETS = tuple(range(-20, 21, 5))
SERVOS = ("180", "210", "240", "feedback")
PERIOD_US = 2000
END_US = 2_000_000
COLUMNS = (
    "rail_m",
    "hinge_rad",
    "travel_m",
    "rail_m_s",
    "hinge_rad_s",
    "travel_m_s",
    "applied_N",
    "applied_Nm",
    "contact_count",
)


@dataclass(frozen=True, slots=True)
class Trial:
    length_mm: int
    job: str
    error_mm: int
    friction: float
    step_us: int
    offset_mm: int
    servo: str

    def __post_init__(self):
        for value, levels in zip(asdict(self).values(), FACTORS, strict=True):
            if type(value) is not type(levels[0]) or value not in levels:
                raise ValueError("outside the assigned contact grid")


FACTORS = (LENGTHS, tuple(JOBS), (-1, 1), (0.2, 0.7), (1000, 500), OFFSETS, SERVOS)


def assignments():
    return (Trial(*values) for values in product(*FACTORS))


def scene(case: Trial) -> str:
    """Planar supported motion. The shaft clears the button, only the pad can touch."""
    length = case.length_mm / 1000
    x, stiffness = JOBS[case.job]
    return f"""<mujoco model="supported finger">
    <compiler angle="radian"/>
    <option timestep="{case.step_us / 1e6}" integrator="implicitfast" solver="Newton"
            cone="elliptic" tolerance="1e-12" iterations="100"/>
    <default>
      <geom friction="{case.friction} 0.005 0.0001" condim="3" solref="0.004 1"/>
    </default>
    <worldbody>
      <body name="stage">
        <joint name="rail" type="slide" axis="1 0 0" damping="8"/>
        <geom type="box" pos="0 0 0.032" size=".01 .01 .004" mass=".2"/>
        <body name="finger">
          <joint name="pivot" axis="0 0 1" damping=".012" armature=".00025"/>
          <geom type="capsule" fromto="0 0 .020 {length} 0 .020" size=".003" density="1100"/>
          <geom name="pad" type="sphere" pos="{length} 0 .008" size=".004" mass=".005"/>
        </body>
      </body>
      <body name="button" pos="{(x + case.error_mm) / 1000} .011 .008">
        <joint name="return" type="slide" axis="0 1 0" stiffness="{stiffness}" damping="4"/>
        <geom name="face" type="box" size=".006 .003 .006" mass=".05"/>
      </body>
    </worldbody>
    <actuator>
      <motor joint="rail" ctrllimited="true" ctrlrange="-8 8"/>
      <motor joint="pivot" ctrllimited="true" ctrlrange="-.18 .18"/>
    </actuator>
    </mujoco>"""


class Reading(NamedTuple):
    acquired_us: int
    rail_m: float
    hinge_rad: float
    travel_m: float
    rail_m_s: float
    hinge_rad_s: float


def _ramp(t_ms: float, width: int = 200) -> float:
    return 0.5 - 0.5 * cos(pi * min(1.0, max(0.0, t_ms / width)))


def command(obs: Reading, offset_mm: int, servo: str) -> tuple[float, float]:
    """One feedback law per named action. No length, friction, task or truth handle."""
    ms = obs.acquired_us / 1000
    rail = offset_mm * 0.001 * (_ramp(ms, 150) - _ramp(ms - 1750, 150))
    press = _ramp(ms - 250) - _ramp(ms - 600) + _ramp(ms - 1000) - _ramp(ms - 1350)
    stroke = 0.24 - 12 * max(0, obs.travel_m - 0.006) if servo == "feedback" else int(servo) / 1000
    force = 1800 * (rail - obs.rail_m) - 30 * obs.rail_m_s
    torque = 6 * (stroke * press - obs.hinge_rad) - 0.065 * obs.hinge_rad_s
    return max(-8.0, min(8.0, force)), max(-0.18, min(0.18, torque))


def simulate(case: Trial) -> np.ndarray:
    """Fresh model, state and zero pending command. Row i records the interval ending at i."""
    model = mujoco.MjModel.from_xml_string(scene(case))
    data = mujoco.MjData(model)
    stride = PERIOD_US // case.step_us
    rows = np.zeros((END_US // case.step_us + 1, len(COLUMNS)), dtype="<f8")
    q, v, control = data.qpos, data.qvel, data.ctrl
    pending = (0.0, 0.0)
    for i in range(len(rows) - 1):
        if i % stride == 0:
            obs = Reading(i * case.step_us, q[0], q[1], q[2], v[0], v[1])
            control[:] = pending
            pending = command(obs, case.offset_mm, case.servo)
        mujoco.mj_step(model, data)
        # mj_step reports contacts used in this interval, before the integration update.
        rows[i + 1] = (q[0], q[1], q[2], v[0], v[1], v[2], *data.actuator_force, data.ncon)
    if any(data.warning.number) or abs(data.time - 2) > 1e-10:
        raise ValueError("invalid simulation")
    return rows


def score(case: Trial, rows: np.ndarray) -> dict:
    """All criteria are on native samples. No extrapolation between measurements."""
    step = case.step_us
    if (
        rows.shape != (END_US // step + 1, len(COLUMNS))
        or not np.isfinite(rows).all()
        or np.any(rows[0])
    ):
        raise ValueError("invalid trace or reset")
    rail, hinge, button = rows.T[:3]
    applied = rows[1:, 6:8]
    if np.any(np.abs(applied) > (8.0, 0.18)) or np.any(applied[: PERIOD_US // step]):
        raise ValueError("invalid drive")

    def span(start_ms, end_ms):
        return slice(start_ms * 1000 // step, end_ms * 1000 // step + 1)

    def first(mask):
        indices = np.flatnonzero(mask)
        return int(indices[0]) * step if len(indices) else None

    minima = [float(button[span(t, t + 100)].min()) for t in (500, 1250)]
    returns = [span(t, t + 100) for t in (900, 1650)] + [slice(-1, None)]
    release = [float(np.abs(button[s]).max()) for s in returns]
    angle = [float(np.abs(hinge[s]).max()) for s in returns]
    peak = float(button.max())
    checks = {
        "press": minima[0] >= 0.006,
        "repeat": minima[1] >= 0.006,
        "travel_limit": peak <= 0.011,
        "clear": max(release) <= 0.0005 and max(angle) <= 0.02,
        "stage_home": bool(abs(rail[-1]) <= 0.0005),
    }
    # Direct drives, unit gear, piecewise constant effort. Count both signs without cancellation.
    delta = np.diff(rows[:, :2], axis=0)
    absolute_work = np.abs(delta * applied).sum(axis=0)
    return {
        "case": asdict(case),
        "scene_sha256": sha256(scene(case).encode()).hexdigest(),
        "trace_sha256": sha256(rows.tobytes()).hexdigest(),
        "samples": len(rows),
        "first_contact_start_us": first(rows[1:, 8] > 0),
        "first_threshold_us": first(button >= 0.006),
        "minimum_m": minima,
        "peak_m": peak,
        "release_m": release,
        "release_rad": angle,
        "final_rail_m": float(rail[-1]),
        "stage_distance_m": float(np.abs(delta[:, 0]).sum()),
        "abs_work_j": absolute_work.tolist(),
        "saturation_us": ((np.abs(applied) >= (8, 0.18)).sum(axis=0) * step).tolist(),
        "checks": checks,
        "completed": all(checks.values()),
    }


def acquire(case: Trial, directory: Path | None = None) -> dict:
    rows = simulate(case)
    result = score(case, rows)
    if directory is not None:
        with (directory / (digest(asdict(case)) + ".npy")).open("xb") as stream:
            np.save(stream, rows, allow_pickle=False)
    return result
