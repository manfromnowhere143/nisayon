"""Development capture using only the installed, pinned CPU stack and public seeds."""

from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import importlib.metadata
import json
import multiprocessing
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import nisayon
from nisayon.engine.assets import POLICY_SHA256, translate_checkpoint
from nisayon.engine.io import file_digest

SEEDS = "792bc5ea9aa22370cad90d1e7374f26d4377ab5f5d0578b699e725984d1d0830"
STACK = {
    "numpy": "1.26.4",
    "mujoco": "3.2.7",
    "robosuite": "1.4.1",
    "robomimic": "0.3.0",
    "torch": "2.5.1",
}
FACTORS = ("calibration", "timing", "observation", "normalization", "reset")
CASES = ["base", "unrelated"] + [f"{name}-{level}" for name in FACTORS for level in (1, 2, 3)]


def init(path):
    global config, policy, keys, simulator, torch, apply
    import robomimic.utils.file_utils as utils
    import robosuite
    import torch

    from nisayon.engine.lift import execute_action

    if file_digest(path) != POLICY_SHA256:
        raise ValueError("unexpected checkpoint")
    simulator, apply = robosuite, execute_action
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    data = translate_checkpoint(torch.load(path, map_location="cpu", weights_only=False))
    policy, _ = utils.policy_from_checkpoint(
        ckpt_dict=data, device=torch.device("cpu"), verbose=False
    )
    keys = tuple(data["shape_metadata"]["all_shapes"])
    config = copy.deepcopy(data["env_metadata"]["env_kwargs"])
    config.update(
        has_renderer=False,
        has_offscreen_renderer=False,
        use_camera_obs=False,
        ignore_done=True,
        use_object_obs=True,
    )
    if data["env_metadata"]["env_name"] != "Lift" or "object" not in keys:
        raise ValueError("expected the frozen low-dimensional Lift task")


def encode(values):
    a = np.concatenate([np.ravel(v) for v in values]).astype("<f8")
    if not np.isfinite(a).all():
        raise ValueError("nonfinite simulation data")
    return a.tobytes()


def capture(job):
    index, seed, case = job
    start = time.perf_counter()
    cpu = time.process_time()
    np.random.seed(seed)
    random.seed(seed)
    torch.manual_seed(seed)
    env = simulator.make("Lift", **copy.deepcopy(config))
    try:
        policy.start_episode()
        obs = env.reset()
        initial = hashlib.sha256(
            encode([env.sim.data.qpos, env.sim.data.qvel, env.sim.data.ctrl, obs["object-state"]])
        ).hexdigest()
        setup = time.perf_counter() - start
        kind, _, dose = case.partition("-")
        level = int(dose or 0)
        lag = (0, 1, 3, 7)[level] if kind == "timing" else 0
        every = (0, 48, 16, 1)[level] if kind == "reset" else 0
        heights = []
        history = []
        trace = hashlib.sha256()
        deployment = {
            "repair_gripper_sign": 1,
            "transport_gripper_sign": 1,
            "suppress_actions": False,
        }
        for t in range(80):
            values = {k: obs["object-state" if k == "object" else k].copy() for k in keys}
            history.append(values)
            ob = history[max(0, t - lag)]
            obj = ob["object"]
            if kind == "calibration":
                shift = (0, 0.002, 0.010, 0.040)[level]
                obj[0] += shift
                obj[7] -= shift
            if kind == "observation":
                obj[7 : 7 + level] *= -1
            if every and t and t % every == 0:
                policy.start_episode()
            intended = np.asarray(policy(ob=ob), dtype=float).copy()
            command = intended.copy()
            if kind == "normalization":
                command[:3] *= (1, 0.95, 0.70, 0.30)[level]
            action = apply(command, deployment)
            obs, _, _, _ = env.step(action)
            height = float(env.sim.data.body_xpos[env.cube_body_id][2])
            if bool(env._check_success()) != (height > 0.84):
                raise ValueError("height predicate differs from simulator")
            heights.append(height)
            trace.update(encode([*ob.values(), intended, action, env.sim.data.qpos, height]))
        simulated_s = float(env.sim.data.time)
    finally:
        env.close()
    return dict(
        block=index,
        seed=seed,
        case=case,
        initial=initial,
        heights=heights,
        trace=trace.hexdigest(),
        sim_s=simulated_s,
        setup_s=setup,
        wall_s=time.perf_counter() - start,
        cpu_s=time.process_time() - cpu,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("seeds", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--phase", choices=["pilot", "development"], required=True)
    args = p.parse_args()
    start = time.perf_counter()
    if "site-packages" not in Path(nisayon.__file__).parts or not sys.flags.isolated:
        p.error("use python -I from the noneditable simulation installation")
    if {k: importlib.metadata.version(k) for k in STACK} != STACK:
        p.error("simulation lock mismatch")
    if file_digest(args.checkpoint) != POLICY_SHA256 or file_digest(args.seeds) != SEEDS:
        p.error("use the pinned checkpoint and public development seeds only")
    seeds = json.loads(args.seeds.read_bytes())
    if len(set(seeds)) != 128 or len(seeds) != 128:
        p.error("invalid development seeds")
    indexes = range(8) if args.phase == "pilot" else range(8, 128)
    jobs = [(i, seeds[i], name) for i in indexes for name in CASES]
    args.out.mkdir(parents=True, exist_ok=False)
    path = args.out / "rows.jsonl.gz"
    with ProcessPoolExecutor(
        max_workers=args.workers,
        initializer=init,
        initargs=(args.checkpoint,),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        with gzip.open(path, "xt", compresslevel=4) as f:
            for n, row in enumerate(pool.map(capture, jobs), 1):
                f.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
                if n % len(CASES) == 0:
                    f.flush()
                    print(n, len(jobs), round(time.perf_counter() - start, 2), flush=True)
    receipt = dict(
        source=file_digest(Path(__file__)),
        stack=STACK,
        nisayon=nisayon.__version__,
        python=sys.version.split()[0],
        workers=args.workers,
        policy=POLICY_SHA256,
        seeds=SEEDS,
        phase=args.phase,
        rows=len(jobs),
        sha256=file_digest(path),
        wall_s=time.perf_counter() - start,
    )
    (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
