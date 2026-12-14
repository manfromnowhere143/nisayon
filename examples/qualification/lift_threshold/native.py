"""Native Lift execution. Each call starts a new environment and resets the policy."""

import argparse
import copy
import hashlib
import math
import random
import time
import uuid
from pathlib import Path

from nisayon.engine.action_regions import ThresholdSender, check_path
from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest

SEEDS = (0, 3000, 3001)
GRID = (*[i / 32 for i in range(17)], 1.0, 2.0)
LIMIT = 192
ROOT = Path(__file__).resolve().parents[3]
DESIGN = ROOT / "docs/experiments/results/lift-threshold-2026-12-14/DESIGN.md"


def _write(path, value):
    with path.open("xb") as f:
        f.write(canonical_bytes(value))


def _stamp(executor, env, ob):
    from nisayon.engine.lift import plain, state

    policy = executor.policy.policy
    hidden = policy._rnn_hidden_state
    memory = (
        None
        if hidden is None
        else [
            (
                list(t.shape),
                str(t.dtype),
                hashlib.sha256(t.detach().cpu().numpy().tobytes()).hexdigest(),
            )
            for t in hidden
        ]
    )
    return digest(
        {
            "sampled_state": state(env),
            "policy_input": plain(executor.policy_observation(ob)),
            "rnn": memory,
            "counter": int(policy._rnn_counter),
        }
    )


def _identity(executor):
    import robomimic
    import robosuite

    from nisayon.engine import action_regions, lift

    package = Path(robosuite.__file__).parent
    files = {
        "adapter": Path(__file__),
        "gate": Path(action_regions.__file__),
        "lift": Path(lift.__file__),
        "lock": ROOT / "uv.lock",
        "task": package / "environments/manipulation/lift.py",
        "gripper": package / "models/grippers/panda_gripper.py",
        "algorithm": Path(robomimic.__file__).parent / "algo/bc.py",
    }
    return {
        "protocol": file_digest(DESIGN),
        "policy": executor.identity["policy_sha256"],
        "policy_config": executor.identity["translated_policy_sha256"],
        "environment": digest(executor.identity["environment"]),
        "sources": {k: file_digest(v) for k, v in files.items()},
        "dependencies": executor.identity["dependencies"],
        "torch": executor.identity["torch"],
    }


def _episode(executor, seed, mode, threshold):
    from nisayon.engine.lift import candidate, execute_action, np, robosuite, torch

    start = time.perf_counter_ns()
    np.random.seed(seed)
    torch.manual_seed(seed)
    random.seed(seed)
    env = robosuite.make(
        executor.checkpoint["env_metadata"]["env_name"],
        **copy.deepcopy(executor.environment_kwargs),
    )
    try:
        executor.policy.start_episode()
        ob = env.reset()
        table = float(env.model.mujoco_arena.table_offset[2])
        if table != 0.8 or env.control_freq != 20 or float(env.sim.data.time) != 0.0:
            raise ValueError("unexpected native reset, rate or table")
        initial = _stamp(executor, env, ob)
        gate = ThresholdSender(threshold) if mode == "cover" else None
        held = None
        sent_at = -2
        rows = []
        reset_ns = time.perf_counter_ns() - start
        for tick in range(60):
            intention = executor.policy(ob=executor.policy_observation(ob))
            q = execute_action(intention, candidate("reference"))
            if gate is not None:
                sent, values = gate.step(q.tolist())
                applied = np.asarray(values, dtype=np.float64)
            else:
                # Direct comparator, with a separate update rule and explicit age.
                if mode == "always":
                    sent = True
                elif mode == "alternate":
                    sent = tick % 2 == 0
                else:
                    sent = tick - sent_at >= 2 or float(np.max(np.abs(q - held))) > threshold
                if sent:
                    held, sent_at = q.copy(), tick
                applied = held.copy()
            proposal = q.tolist()
            issued = applied.tolist()
            ob, _, _, _ = env.step(applied)
            height = float(env.sim.data.body_xpos[env.cube_body_id][2])
            stamp = _stamp(executor, env, ob)
            rows.append([proposal, issued, sent, height, float(env.sim.data.time), stamp])
            success = bool(env._check_success())
            if success != (height > table + 0.04):
                raise ValueError("native task mismatch")
            if success:
                break
        result = {"reset": initial, "rows": rows, "reset_ns": reset_ns}
        if gate is not None:
            result["region"] = [gate.region.first, gate.region.last]
        return result
    finally:
        env.close()


def _read_cover(folder, seed):
    for i in range(LIMIT):
        path = folder / "cover" / f"{seed}-{i}.json"
        row = decode_json(path.read_bytes())
        trace = row["rows"]
        region = check_path(
            [r[0] for r in trace],
            [r[1] for r in trace],
            [r[2] for r in trace],
            threshold=row["threshold"],
        )
        yield region
        if region.next_threshold is None:
            break


def run(folder, assets, phase, selected=None):
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    if phase == "cover":
        folder.mkdir(parents=True)
    dest = folder / phase
    dest.mkdir()
    process = uuid.uuid4().hex
    _write(dest / "started.json", {"process": process, "phase": phase})
    from nisayon.engine.assets import POLICY_NAME
    from nisayon.engine.lift import LiftExecutor

    executor = LiftExecutor(assets / POLICY_NAME)
    identity = _identity(executor)
    if phase == "cover":
        _write(folder / "identity.json", identity)
    elif canonical_bytes(identity) != (folder / "identity.json").read_bytes():
        raise ValueError("execution context changed")
    context = digest(identity)
    setup = time.perf_counter_ns() - start
    calls = 0

    def execute(seed, mode, threshold, label):
        nonlocal calls
        before, pc = time.perf_counter_ns(), time.process_time_ns()
        item = dict(
            seed=seed, mode=mode, threshold=threshold, context=context, process=process, order=calls
        )
        _write(dest / f"{label}.start.json", item)
        try:
            record = _episode(executor, seed, mode, threshold)
        except Exception as exc:
            _write(
                dest / f"{label}.error.json",
                {
                    "type": type(exc).__name__,
                    "elapsed_ns": time.perf_counter_ns() - before,
                    "cpu_ns": time.process_time_ns() - pc,
                },
            )
            raise
        calls += 1
        _write(
            dest / f"{label}.json",
            {
                **item,
                **record,
                "wall_ns": time.perf_counter_ns() - before,
                "cpu_ns": time.process_time_ns() - pc,
            },
        )
        return record

    for seed in SEEDS:
        if phase == "cover":
            t = 0.0
            for i in range(LIMIT):
                result = execute(seed, "cover", t, f"{seed}-{i}")
                low, high = result["region"]
                if low != t or high < t:
                    raise ValueError("inconsistent path boundary")
                if high == 2.0:
                    break
                t = math.nextafter(high, math.inf)
            print("cover", seed, i + 1, "last", high, flush=True)
        elif phase == "challenge":
            for mode in ("always", "alternate"):
                execute(seed, mode, None, f"{seed}-{mode}")
            for i, threshold in enumerate(GRID):
                execute(seed, "grid", threshold, f"{seed}-grid-{i}")
            for i, region in enumerate(_read_cover(folder, seed)):
                execute(seed, "endpoint", region.last, f"{seed}-edge-{i}")
            print("challenge", seed, calls, flush=True)
        else:
            execute(seed, "selected", selected, str(seed))
    elapsed = time.perf_counter_ns() - start
    _write(
        dest / "completed.json",
        dict(
            process=process,
            calls=calls,
            wall_ns=elapsed,
            cpu_ns=time.process_time_ns() - cpu,
            setup_ns=setup,
        ),
    )
    print(phase, calls, elapsed / 1e9, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["cover", "challenge", "selected"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--threshold", type=float)
    args = parser.parse_args()
    if args.phase == "selected":
        if args.threshold is None or not 0.0 <= args.threshold <= 2.0:
            parser.error("selected requires a threshold in [0,2]")
    elif args.threshold is not None:
        parser.error("only selected takes an explicit threshold")
    run(args.folder, args.assets, args.phase, args.threshold)


if __name__ == "__main__":
    main()
