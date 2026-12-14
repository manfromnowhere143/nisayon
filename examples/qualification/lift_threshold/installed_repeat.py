"""Repeat twelve exposed trajectories using the installed sender outside the checkout."""

import argparse
import copy
import itertools
import json
import random
import time
from importlib.metadata import version
from pathlib import Path

from nisayon.engine.action_regions import ThresholdSender
from nisayon.engine.assets import POLICY_SHA256, translate_checkpoint
from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest
from nisayon.qualification.bundle import _read_bundle

PIN = "059991e57700616baca6aa34111fdc5e3bde994fb815e0172d03b7e748197c3c"
POINTS = (0.014635812491178513, 0.01640268601477146, 0.023789018392562866, 2.0)


def repeat(checkpoint, archive, output):
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    output.mkdir(parents=True)
    if file_digest(checkpoint) != POLICY_SHA256:
        raise ValueError("unexpected model bytes")
    _, files, sha = _read_bundle(
        archive, schema="nisayon.lift_threshold.triple.v1", identity_field="protocol_sha256"
    )
    if sha != PIN:
        raise ValueError("unexpected direct comparison")
    import numpy as np
    import robomimic.utils.file_utils as loader
    import robosuite
    import torch

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    model = translate_checkpoint(torch.load(checkpoint, map_location="cpu", weights_only=False))
    policy, _ = loader.policy_from_checkpoint(
        ckpt_dict=model, device=torch.device("cpu"), verbose=False
    )
    setup = time.perf_counter_ns() - start
    task = model["env_metadata"]
    log = []
    for i, (d, seed) in enumerate(itertools.product(POINTS, (220021, 220026, 220029))):
        before = time.perf_counter_ns()
        request = dict(order=i, threshold=d, seed=seed)
        (output / f"{i}.start.json").write_bytes(canonical_bytes(request))
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        kwargs = copy.deepcopy(task["env_kwargs"])
        kwargs.update(
            has_renderer=False, has_offscreen_renderer=False, ignore_done=True, use_camera_obs=False
        )
        env = robosuite.make(task["env_name"], **kwargs)
        rows = []
        try:
            policy.start_episode()
            obs = env.reset()
            sender = ThresholdSender(d)
            reset = time.perf_counter_ns() - before
            for _ in range(60):
                x = {
                    k: obs["object-state" if k == "object" else k].copy()
                    for k in model["shape_metadata"]["all_shapes"]
                }
                q = np.asarray(policy(ob=x), dtype=float).clip(-1, 1).tolist()
                sent, applied = sender.step(q)
                obs, _, _, _ = env.step(np.asarray(applied))
                z = float(env.sim.data.body_xpos[env.cube_body_id, 2])
                rows.append([q, applied, sent, z, float(env.sim.data.time)])
                if z > 0.8 + 0.04:
                    break
        finally:
            env.close()
        (output / f"{i}.json").write_bytes(canonical_bytes(rows))
        # Score after execution. No future observation from the archive is fed to the policy.
        old = decode_json(files[f"evidence/triple/{i}.json"])
        expected = [row[:5] for row in old["rows"]]
        match = (
            old["threshold"] == d
            and old["seed"] == seed
            and canonical_bytes(expected) == canonical_bytes(rows)
        )
        log.append(
            dict(
                **request,
                rows_sha256=digest(rows),
                reference_sha256=digest(expected),
                matched=match,
                calls=len(rows),
                updates=sum(r[2] for r in rows),
                completed=rows[-1][3] > 0.8 + 0.04,
                reset_ns=reset,
                wall_ns=time.perf_counter_ns() - before,
            )
        )
    result = dict(
        archive=PIN,
        policy=POLICY_SHA256,
        attempts=log,
        versions={
            p: version(p)
            for p in ("nisayon-workspace", "numpy", "torch", "mujoco", "robomimic", "robosuite")
        },
        setup_ns=setup,
        wall_ns=time.perf_counter_ns() - start,
        cpu_ns=time.process_time_ns() - cpu,
    )
    (output / "repeat.json").write_text(json.dumps(result, indent=2) + "\n")
    if not all(r["matched"] for r in log):
        raise ValueError("different installed execution")
    print("Matched", len(log), "trajectories,", sum(r["calls"] for r in log), "calls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    repeat(args.checkpoint, args.archive, args.output)
