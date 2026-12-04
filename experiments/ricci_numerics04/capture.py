"""Reconstruct original policy computation and retain complete selected QPs.

This observer returns the original solver result. It never applies an alternative
action to recorded observations. Frozen source and native inputs are checked before
execution; commands must reproduce exactly for a valid capture.
"""

import argparse
import importlib.metadata
import json
import shutil
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np
import osqp
from experiments.ricci_brain02.contact_audit import constraints
from experiments.ricci_brain02.evidence import rows_at, sha256, verify_files, write_json
from nisayon.engine.io import decode_json


def selected(tick: int, length: int, accepted: bool) -> bool:
    return tick % 50 == 0 or 295 <= tick <= 305 or tick >= length - 3 or not accepted


def capture(frozen, expected_freeze, variant, native, anchor, expected_anchor, out):
    if sha256(frozen / "freeze.json") != expected_freeze or sha256(anchor) != expected_anchor:
        raise ValueError("freeze or retained index identity differs")
    freeze = decode_json((frozen / "freeze.json").read_bytes())
    binding = freeze["variants"][variant]
    source = frozen / variant / "experiments/ricci_brain01"
    current = {
        str(p.relative_to(source)): sha256(p)
        for p in source.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    if current != binding["producer_files"]:
        raise ValueError("producer identity differs")
    protocol_path = frozen / f"{variant}-protocol.json"
    if sha256(protocol_path) != binding["protocol_sha256"]:
        raise ValueError("protocol differs")
    protocol = decode_json(protocol_path.read_bytes())
    if sha256(native / "index.json") != expected_anchor:
        raise ValueError("native index differs from retained anchor")
    index = decode_json(anchor.read_bytes())
    if [(x["id"], x["config"]) for x in index] != [
        (x["id"], x["config"]) for x in protocol["episodes"]
    ]:
        raise ValueError("complete assignment differs")
    from ricci_brain import policy as producer
    from ricci_brain.interfaces import TaskIntent, observation_from_dict
    from ricci_brain.model import load_robot

    if Path(producer.__file__).resolve() != source / "ricci_brain/policy.py":
        raise ValueError("wrong imported producer")
    if osqp.__version__ != "1.0.4":
        raise ValueError("reconstruction requires original OSQP 1.0.4")
    out.mkdir(parents=True, exist_ok=False)
    code = out / "source"
    code.mkdir()
    for path in (Path(__file__), Path(__file__).with_name("CONTRACT.md")):
        shutil.copyfile(path, code / path.name)
    source_sha = sha256(code / "capture.py")
    contract_sha = sha256(code / "CONTRACT.md")
    versions = {
        name: importlib.metadata.version(name) for name in ("numpy", "scipy", "mujoco", "osqp")
    }
    original = osqp.OSQP
    calls = []

    class Observer:
        def __init__(self):
            self.inner = original()
            self.warm_x = np.array([], dtype=float)

        def setup(self, **kwargs):
            self.args = kwargs
            start = time.perf_counter()
            answer = self.inner.setup(**kwargs)
            self.setup_s = time.perf_counter() - start
            return answer

        def warm_start(self, **kwargs):
            self.warm_x = np.array(kwargs["x"], copy=True)
            return self.inner.warm_start(**kwargs)

        def solve(self, **kwargs):
            start = time.perf_counter()
            result = self.inner.solve(**kwargs)
            calls.append(
                (self.args, self.warm_x, result, self.setup_s, time.perf_counter() - start)
            )
            return result

    records, episodes = [], []
    started = time.perf_counter()
    with patch("osqp.OSQP", Observer):
        for case in index:
            name = case["id"]
            if Path(name).name != name:
                raise ValueError("unsafe episode name")
            episode = native / name
            verified = verify_files(episode, case["manifest_sha256"])
            config = decode_json((episode / "private-config.json").read_bytes())
            if any(config.get(k) != v for k, v in case["config"].items()):
                raise ValueError("episode configuration differs")
            rows = rows_at(episode)
            reference, _ = load_robot(timestep=config["timestep"], iterations=config["iterations"])
            policy = producer.Policy(
                reference,
                TaskIntent(kind=config["task"]),
                arm=config["arm"],
                shared_action=config["shared_action"],
            )
            retained = 0
            solver_calls = 0
            missing_selected_calls = []
            for tick, row in enumerate(rows):
                if row["tick"] != tick or row["t"] != tick * 0.02:
                    raise ValueError("recorded clock differs")
                calls.clear()
                mode = (
                    config["scenario"]
                    if config["arm"] in ("fixed", "privileged")
                    and row["t"] >= config["onset"] + config["privileged_delay"]
                    else None
                )
                elapsed = (
                    0.03
                    if config["scenario"] == "deadline"
                    and config["onset"] <= row["t"] < config["onset"] + config["dropout_duration"]
                    else 0.02
                )
                obs = row["observation"]
                command, meta = policy.step(
                    None if obs is None else observation_from_dict(obs.copy()),
                    tick,
                    row["t"],
                    mode,
                    modeled_elapsed_s=elapsed,
                )
                same = (
                    command.tick == row["command"]["tick"]
                    and np.array_equal(command.torque_nm, row["command"]["torque_nm"])
                    and command.disposition == row["command"]["disposition"]
                    and command.release_fixture == row["command"]["release_fixture"]
                )
                if not same:
                    write_json(
                        out / "reproduction-failure.json",
                        {
                            "case": name,
                            "tick": tick,
                            "maximum_torque_difference": float(
                                np.max(
                                    np.abs(
                                        np.array(command.torque_nm) - row["command"]["torque_nm"]
                                    )
                                )
                            ),
                            "observed_disposition": command.disposition,
                            "recorded_disposition": row["command"]["disposition"],
                        },
                    )
                    raise ValueError("reconstructed command differs")
                if len(calls) > 1:
                    raise ValueError("unexpected multiple solves per tick")
                solver_calls += len(calls)
                accept = bool(meta["controller"]["ok"])
                if not selected(tick, len(rows), accept):
                    continue
                if not calls:
                    missing_selected_calls.append(
                        {"tick": tick, "status": meta["controller"]["status"]}
                    )
                    continue
                args, warm_x, result, setup_s, solve_s = calls[0]
                A, lower, upper, tolerances, labels = constraints(args)
                P = args["P"].toarray()
                if not np.array_equal(P, P.T):
                    raise ValueError("producer objective is not exactly symmetric")
                file = out / f"{name}-{tick:04d}.npz"
                np.savez_compressed(
                    file,
                    P=P,
                    q=args["q"],
                    A=A,
                    lower=lower,
                    upper=upper,
                    tolerances=tolerances,
                    warm_x=warm_x,
                    original_x=np.array([]) if result.x is None else result.x,
                    original_y=np.array([]) if result.y is None else result.y,
                )
                records.append(
                    {
                        "case": name,
                        "tick": tick,
                        "matrix": file.name,
                        "sha256": sha256(file),
                        "bytes": file.stat().st_size,
                        "constraint_families": labels,
                        "original_accepted": accept,
                        "original_status": result.info.status,
                        "original_status_val": result.info.status_val,
                        "original_iterations": result.info.iter,
                        "observed_setup_s": setup_s,
                        "observed_solve_s": solve_s,
                        "original_settings": {
                            k: v for k, v in args.items() if k not in {"P", "q", "A", "l", "u"}
                        },
                    }
                )
                retained += 1
            episodes.append(
                {
                    "case": name,
                    "verified": verified,
                    "commands_reproduced_exactly": len(rows),
                    "solver_calls": solver_calls,
                    "selected_matrices": retained,
                    "selected_ticks_without_solver_call": missing_selected_calls,
                }
            )
            write_json(
                out / "capture.json",
                {
                    "schema": "ricci.numerics04.capture.v1",
                    "complete": False,
                    "variant": variant,
                    "freeze_sha256": expected_freeze,
                    "anchor_sha256": expected_anchor,
                    "episodes": episodes,
                    "matrices": records,
                },
            )
            print(
                json.dumps({"case": name, "commands": len(rows), "matrices": retained}), flush=True
            )
    answer = decode_json((out / "capture.json").read_bytes())
    if sha256(Path(__file__)) != source_sha:
        raise ValueError("capture source changed during reconstruction")
    answer.update(
        complete=True,
        wall_s=time.perf_counter() - started,
        capture_source_sha256=source_sha,
        contract_sha256=contract_sha,
        versions=versions,
        scope="Original computation reconstruction only; alternatives require fresh downstream physics.",
    )
    write_json(out / "capture.json", answer)
    return answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--variant", choices=("legacy", "candidate"), required=True)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--anchor", type=Path, required=True)
    parser.add_argument("--anchor-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    capture(
        args.frozen.resolve(),
        args.freeze_sha256,
        args.variant,
        args.native.resolve(),
        args.anchor.resolve(),
        args.anchor_sha256,
        args.out.resolve(),
    )


if __name__ == "__main__":
    main()
