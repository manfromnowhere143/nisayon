"""Local CPU capture for one fixed feedback experiment on the lab contact model."""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

from nisayon.lab import contact, protocol
from nisayon.qualification.native_measurements import _runtime, _state

from .io import file_digest

_ROOT = Path(__file__).resolve().parents[1]
_SOURCES = {
    "orchestrator": "engine/succession.py",
    "adapter": "engine/slider_native.py",
    "contact": "lab/contact.py",
    "protocol": "lab/protocol.py",
    "measurements": "qualification/measurements.py",
    "models": "qualification/models.py",
    "io": "engine/io.py",
    "native_measurements": "qualification/native_measurements.py",
    "declarations": "engine/declarations.py",
    "conditions": "qualification/conditions.py",
    "bundle": "qualification/bundle.py",
    "evaluator": "engine/succession_review.py",
}


def _sources():
    return {name: file_digest(_ROOT / path) for name, path in _SOURCES.items()}


_IMPORTED = _sources()


def _xml():
    defaults = {name: row[0] for name, row in protocol.PARAMETERS.items()}
    return contact.model_xml(defaults, "reference")


def _reset(mj, np, xml, velocity):
    model = mj.MjModel.from_xml_string(xml)
    if model.nplugin or model.opt.timestep != 0.001:
        raise ValueError("unsupported plant")
    data = mj.MjData(model)
    mj.mj_step(model, data, nstep=200)
    data.time = 0.0
    data.qpos[0] = 0.0
    data.qvel[:] = [velocity / 1000, 0.0]
    data.qacc_warmstart[:] = 0.0
    return model, data, _state(mj, np, model, data)


def bindings():
    """Pin producer, data interpretation, selected loaded libraries and settled template."""
    sources = _sources()
    if sources != _IMPORTED or contact.IMPORTED_SOURCE != protocol.source_identity():
        raise ValueError("execution sources changed since import")
    mj, np = _runtime()
    if mj.mj_versionString() != "3.3.2" or np.__version__ != "1.26.4":
        raise ValueError("install the locked native group")
    xml = _xml()
    libraries = list(Path(mj.__file__).parent.glob("libmujoco*"))
    if len(libraries) != 1:
        raise ValueError("ambiguous MuJoCo native library")
    _, data, template = _reset(mj, np, xml, 0)
    if any(data.warning.number):
        raise ValueError("warning on reference reset")
    return {
        "evaluator": sources.pop("evaluator"),
        "source": sources,
        "runtime": protocol.runtime_identity(),
        "xml": hashlib.sha256(xml.encode()).hexdigest(),
        "libraries": {
            "mujoco": file_digest(libraries[0]),
            "functions": file_digest(Path(mj._functions.__file__)),
            "numpy": file_digest(Path(np.core._multiarray_umath.__file__)),
        },
        "reset": template,
    }


def execute(config, velocity):
    """Construct the entire episode anew. One row per simulated millisecond."""
    mj, np = _runtime()
    start = time.perf_counter_ns()
    model, data, initial = _reset(mj, np, _xml(), velocity)
    reset = time.perf_counter_ns() - start
    rows = []
    for tick in range(500):
        if tick % config["hold_ms"] == 0:
            error = 0.1 - float(data.qpos[0])
            force = config["kp"] * error - config["kd"] * float(data.qvel[0])
            data.ctrl[0] = min(6.0, max(-6.0, force))
        mj.mj_step(model, data)
        rows.append(
            [
                float(data.qpos[0]),
                float(data.qvel[0]),
                float(data.ctrl[0]),
                float(data.qfrc_actuator[0]),
                float(data.qacc[0]),
                float(data.qfrc_constraint[0]),
            ]
        )
    return {
        "initial": initial,
        "rows": rows,
        "warnings": int(sum(data.warning.number)),
        "steps": len(rows),
        "end_s": float(data.time),
    }, reset
