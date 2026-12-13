"""Check the pinned study against a fresh MuJoCo solve using only the logged commands."""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

from reference import check
from review import DEFAULT, PIN, read, review

from nisayon.engine.io import decode_json, digest, file_digest
from nisayon.engine.succession_review import BUNDLE, XML
from nisayon.qualification.bundle import _read_bundle
from nisayon.qualification.native_measurements import _runtime, _state


def plant():
    raw = Path(__file__).with_name("slider.xml").read_bytes()
    check(hashlib.sha256(raw).hexdigest() == XML, "wrong model")
    mj, np = _runtime()
    check(mj.mj_versionString() == "3.3.2" and np.__version__ == "1.26.4", "wrong runtime")
    return mj, np, raw.decode()


def reproduce(plant_data, velocity, trace):
    """Discard recorded future states as inputs. Require exact numeric equality on this host."""
    mj, np, xml = plant_data
    model = mj.MjModel.from_xml_string(xml)
    data = mj.MjData(model)
    mj.mj_step(model, data, nstep=200)
    data.time = 0.0
    data.qpos[0] = 0.0
    data.qvel[:] = [velocity / 1000, 0.0]
    data.qacc_warmstart[:] = 0.0
    check(_state(mj, np, model, data) == trace["initial"], "different integration state")
    check(len(trace["rows"]) == 500, "wrong horizon")
    absent = 0
    for tick, row in enumerate(trace["rows"], 1):
        data.ctrl[0] = row[2]
        mj.mj_step(model, data)
        outputs = (
            data.qpos[0],
            data.qvel[0],
            data.qfrc_actuator[0],
            data.qacc[0],
            data.qfrc_constraint[0],
        )
        for i, value in zip((0, 1, 3, 4, 5), outputs, strict=True):
            if row[i] is None:
                check(i == 0 and tick == 500, "unexpected missing signal")
                absent += 1
            else:
                check(float(value) == row[i], f"physics mismatch at step {tick}, column {i}")
    check(not any(data.warning.number) and data.time == trace["end_s"], "different termination")
    return absent


def trials(arm, saved):
    if arm in ("full", "conventional", "sdk"):
        path = DEFAULT / (arm + ".json.gz")
        check(file_digest(path) == saved["sha256"], "wrong panel")
        for frame in decode_json(gzip.decompress(path.read_bytes())):
            for trial in frame["trials"]:
                yield trial["mm_s"], trial["trace"]
    else:
        path = DEFAULT / (arm + ".nisayon.zip")
        check(file_digest(path) == saved["bundle_sha256"], "wrong bundle")
        _, raw, _ = _read_bundle(path, schema=BUNDLE, identity_field="campaign_sha256")
        events = [
            decode_json(v)
            for k, v in raw.items()
            if k not in ("assessment.json", "evidence/0000.json")
        ]
        starts = {digest(e): e["data"]["mm_s"] for e in events if e["kind"] == "start"}
        for event in events:
            if event["kind"] == "result" and event["data"]["status"] == "executed":
                result = event["data"]
                yield starts[result["start"]], result["trace"]


def main():
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    decisions = review(DEFAULT, PIN)
    index = read(DEFAULT / "index.json", PIN)
    freeze = read(DEFAULT / "freeze.json", index["freeze"])
    system = plant()
    mj, np, _ = system
    (library,) = Path(mj.__file__).parent.glob("libmujoco*")
    libraries = {
        "mujoco": file_digest(library),
        "functions": file_digest(Path(mj._functions.__file__)),
        "numpy": file_digest(Path(np.core._multiarray_umath.__file__)),
    }
    results = {}
    for arm, info in decisions.items():
        saved = read(DEFAULT / (arm + ".json"), index["arms"][arm])
        missing = [reproduce(system, velocity, trace) for velocity, trace in trials(arm, saved)]
        check(len(missing) == info["assigned"] and sum(missing) == len(info["missing"]), "coverage")
        results[arm] = {
            "horizons": len(missing),
            "signals_checked": len(missing) * 500 * 5 - sum(missing),
            "unobserved": sum(missing),
        }
    check(
        not {
            "nisayon.engine.slider_native",
            "nisayon.engine.succession",
            "comparison",
        }.intersection(sys.modules),
        "producer import",
    )
    return {
        "index_sha256": PIN,
        "model_sha256": XML,
        "same_selected_binaries": libraries == freeze["bindings"]["libraries"],
        "libraries": libraries,
        "replays": results,
        "inclusive_wall_ns": time.perf_counter_ns() - start,
        "inclusive_cpu_ns": time.process_time_ns() - cpu,
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
