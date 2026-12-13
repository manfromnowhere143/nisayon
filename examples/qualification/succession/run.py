"""One smoke campaign or the full fixed comparison and separate live succession."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import comparison
import reference
from comparison import clock, elapsed

from nisayon.engine import slider_native
from nisayon.engine import succession as campaign
from nisayon.engine.io import decode_json, file_digest, write_json
from nisayon.engine.succession_review import RULE, review_campaign

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "protocol.json"
# Exposed integration checks in addition to the three exploratory velocities.
HARNESS = [0, 20, 40, 60, 80, 100, 120]


def die_mid_trial(store, token, marker):
    """Test harness only. Kill this process during a real, measured native rollout."""
    import mujoco

    step = mujoco.mj_step
    count = 0

    def measured(model, data, *args, **kwargs):
        nonlocal count
        step(model, data, *args, **kwargs)
        if args or kwargs:
            return
        count += 1
        if count == 125:
            with marker.open("x") as stream:
                json.dump(
                    {
                        "post_reset_steps": count,
                        "time_s": float(data.time),
                        "x_m": float(data.qpos[0]),
                        "enrollment": token,
                    },
                    stream,
                )
                stream.flush()
                os.fsync(stream.fileno())
            os.kill(os.getpid(), signal.SIGKILL)

    with patch.object(mujoco, "mj_step", measured):
        campaign.resume(store, token, max_trials=1)
    raise RuntimeError("process interruption did not occur")


def _interrupt(store, token, out):
    prefix = campaign.resume(store, token, max_trials=1)
    marker = out / "interruption.json"
    began = clock()
    killed = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "--interrupt",
            str(store),
            token,
            str(marker),
        ],
        timeout=60,
        check=False,
    )
    cost = elapsed(began)
    reference.check(killed.returncode == -signal.SIGKILL, "wrong process outcome")
    partial = campaign.inspect_campaign(store, since=prefix["checkpoint"])
    reference.check(
        partial["active"]["pending"]["slot"] == 1
        and partial["active"]["trials"] == prefix["active"]["trials"],
        "lost trial boundary",
    )
    proof = decode_json(marker.read_bytes())
    reference.check(
        proof["enrollment"] == token
        and proof["post_reset_steps"] == 125
        and abs(proof["time_s"] - 0.125) < 1e-12,
        "wrong interruption point",
    )
    return {
        **proof,
        "returncode": killed.returncode,
        "worker": cost,
        "completed_prefix": prefix["checkpoint"],
        "pending": partial["checkpoint"],
    }


def _missing(store, token, velocity):
    execute = slider_native.execute

    def masked(config, v):
        trace, cost = execute(config, v)
        if v == velocity and config == {"kp": 152, "kd": 10, "hold_ms": 1}:
            trace["rows"][-1][0] = None
        return trace, cost

    with patch.object(slider_native, "execute", masked):
        return campaign.resume(store, token)


def reduce_stage(stage):
    return {
        "status": stage["status"],
        "failures": stage["failures"],
        "readings": [
            {
                "velocity": t["mm_s"],
                "role": t["role"],
                "metrics": t["metrics"],
                "trajectory": t["trajectory"],
            }
            for t in stage["trials"]
        ],
    }


def run_engine(out, spec, arm):
    began = clock()
    store = out / "local" / arm
    panels = spec[arm]
    known = spec["development_mm_s"] + HARNESS
    if arm != "smoke":
        known += [v for p in spec["smoke"] for v in p]
    if arm == "live":
        known += [v for p in spec["fixed"] for v in p]
    report = campaign.create_campaign(store, spec["baseline"], panels=panels, known_mm_s=known)
    genesis = report["checkpoint"]
    setup = elapsed(began)
    costs = []
    death = None
    for i, panel in enumerate(panels):
        start = clock()
        config = (
            spec["baseline"]
            if i == 0
            else (
                report["accepted"] if i == len(panels) - 1 else spec["stages"][i - 1]["candidate"]
            )
        )
        if arm == "fixed":
            expected = reference.fixed_configs(spec, i)
            reference.check(
                expected["candidate"] == config
                and (not i or i == len(panels) - 1 or expected["parent"] == report["accepted"]),
                "fixed stream diverged",
            )
        token = campaign.enroll(
            store, config, expected_parent=report["head"], expected_checkpoint=report["checkpoint"]
        )
        declaration = elapsed(start)
        start = clock()
        if arm == "live" and i == 2:
            death = _interrupt(store, token, out)
            recover = clock()
            report = campaign.resume(store, token, since=death["pending"])
            death["recovery_and_remaining_trials"] = elapsed(recover)
        elif i == 5:
            report = _missing(store, token, panel[0])
        else:
            report = campaign.resume(store, token)
        costs.append({"declare": declaration, "execution_and_commit": elapsed(start)})
        print(arm, i, report["stages"][-1]["status"], "accepted", report["accepted"], flush=True)
    path = out / (arm + ".nisayon.zip")
    start = clock()
    exported = campaign.export_campaign(store, path, expected_checkpoint=report["checkpoint"])
    export = elapsed(start)
    start = clock()
    reviewed = review_campaign(
        path, expected_checkpoint=report["checkpoint"], expected_campaign=genesis
    )
    reference.check(reviewed == report, "portable review disagreement")
    review = elapsed(start)
    return {
        "arm": arm,
        **exported,
        "decisions": [reduce_stage(s) for s in report["stages"]],
        "death": death,
        "accepted": report["accepted"],
        "confirmation": report["confirmation"],
        "cost": {
            "setup": setup,
            "phases": costs,
            "export": export,
            "review": review,
            "inclusive": elapsed(began),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--study", action="store_true")
    parser.add_argument("--interrupt", nargs=3, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.interrupt:
        directory, token, marker = args.interrupt
        die_mid_trial(Path(directory), token, Path(marker))
    if args.output is None:
        parser.error("--output NEW_DIRECTORY is required")
    out = args.output.resolve()
    out.mkdir(parents=True)
    start = clock()
    spec = decode_json(PROTOCOL.read_bytes())
    reference.check(spec["rules"] == RULE, "study requires the frozen rule")
    code = [Path(__file__), Path(comparison.__file__), Path(reference.__file__), PROTOCOL]
    sources = {f.name: file_digest(f) for f in code}
    intake = {
        "spec": spec,
        "files": sources,
        "bindings": slider_native.bindings(),
        "known_harness_mm_s": HARNESS,
        "mode": "study" if args.study else "smoke",
    }
    write_json(out / "freeze.json", intake)
    setup = elapsed(start)
    arms = {}
    if args.study:
        for key in ("full", "conventional", "sdk"):
            arms[key] = comparison.run_fixed(out, spec, key)
            write_json(out / (key + ".json"), arms[key])
            print(key, [d["status"] for d in arms[key]["decisions"]], flush=True)
        arms["fixed"] = run_engine(out, spec, "fixed")
        write_json(out / "fixed.json", arms["fixed"])
        for key in ("conventional", "sdk", "fixed"):
            reference.check(
                arms[key]["decisions"] == arms["full"]["decisions"],
                "fixed comparison differs, retain and investigate " + key,
            )
        arms["live"] = run_engine(out, spec, "live")
        write_json(out / "live.json", arms["live"])
    else:
        arms["smoke"] = run_engine(out, spec, "smoke")
        write_json(out / "smoke.json", arms["smoke"])
    reference.check(sources == {f.name: file_digest(f) for f in code}, "source changed")
    pins = {name: file_digest(out / (name + ".json")) for name in arms}
    write_json(
        out / "index.json",
        {
            "freeze": file_digest(out / "freeze.json"),
            "arms": pins,
            "intake": setup,
            "inclusive": elapsed(start),
        },
    )
    print("index SHA-256", file_digest(out / "index.json"))


if __name__ == "__main__":
    main()
