"""Offline CLI conversion, handoff fault injection and native reader checks for LeRobot #5627."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODULE = "lerobot.scripts.convert_dataset_v21_to_v30"
FIXTURES = {"dev-data": 2, "confirm-data": 3, "dev-video-v2": 2, "confirm-video": 3}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(root):
    return {str(p.relative_to(root)): digest(p) for p in sorted(root.rglob("*")) if p.is_file()}


def exchange(a, b):
    temp = a.with_name("exchange-temp")
    assert a.exists() and b.exists() and not temp.exists()
    a.rename(temp)
    b.rename(a)
    temp.rename(b)


def run(args):
    base = args.out.resolve()
    base.mkdir(parents=True, exist_ok=False)
    root = base / "dataset"
    source = args.fixtures.resolve() / args.case
    original = tree(source)
    label = source / "source-manifest.json"
    labels = json.loads(label.read_text())
    cli = args.code.resolve() / "src/lerobot/scripts/convert_dataset_v21_to_v30.py"
    n = FIXTURES[args.case]
    video = bool(labels["camera_keys"])
    data_limit = 100 if video else 1
    video_limit = 1 if args.case.startswith("confirm") else 100
    env = dict(
        os.environ,
        PYTHONPATH=str(args.code.resolve() / "src"),
        PYTHONNOUSERSITE="1",
        HF_HUB_OFFLINE="1",
        HF_DATASETS_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        HF_HOME=str(base / "hf"),
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
    checks = {
        "fixture": args.case,
        "fault": args.fault,
        "shards": n,
        "converter_sha256": digest(cli),
        "source_manifest_sha256": digest(label),
        "harness_sha256": digest(args.harness),
        "commands": {},
        "readers": {},
    }
    start = time.monotonic()

    def execute(key, argv):
        begin = time.monotonic()
        with (base / (key + ".log")).open("xb") as log:
            p = subprocess.run(
                [sys.executable, *argv],
                cwd=base,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=150,
                check=False,
            )
        checks["commands"][key] = dict(
            exit=p.returncode, start_s=round(begin - start, 3), end_s=round(time.monotonic() - start, 3)
        )
        return p.returncode

    def convert(key, target, *extra):
        return execute(
            key,
            [
                "-m",
                MODULE,
                "--repo-id",
                "local/identity",
                "--root",
                str(target),
                "--push-to-hub=false",
                "--data-file-size-in-mb",
                str(data_limit),
                "--video-file-size-in-mb",
                str(video_limit),
                *extra,
            ],
        )

    def worker(k):
        code = convert(f"worker-{k}", root, "--num-shards", str(n), "--shard-id", str(k))
        assert code == 0, f"worker-{k}.log"
        assert not (base / "dataset_old").exists() and not (base / "dataset_v30").exists()

    def inspect(key, target):
        for backend in ["pyav", "torchcodec"] if video else ["pyav"]:
            name = key + "-" + backend
            result = base / (name + ".json")
            code = execute(
                name,
                [
                    str(args.harness.resolve()),
                    "inspect",
                    "--source",
                    str(source),
                    "--output",
                    str(target),
                    "--video-backend",
                    backend,
                    "--result",
                    str(result),
                ],
            )
            obs = json.loads(result.read_text())
            assert obs["source_manifest_sha256"] == digest(label)
            data = obs["consumer"]
            assert code == int(bool(data["issues"]))
            checks["readers"][name] = {k: v for k, v in data.items() if k != "issues"}
            checks["readers"][name]["issues"] = dict(Counter(i["kind"] for i in data["issues"]))

    shutil.copytree(source, root)
    assert tree(root) == original
    if args.fault == "clean":
        baseline = base / "sequential"
        shutil.copytree(source, baseline)
        assert convert("sequential", baseline) == 0
        assert tree(base / "sequential_old") == original
        inspect("sequential", baseline)

    if args.fault == "stale":
        cameras = [root / "videos/chunk-000" / c / "episode_000000.mp4" for c in labels["camera_keys"]]
        exchange(*cameras)
        worker(0)
        exchange(*cameras)
        for k in range(1, n):
            worker(k)
    elif args.case.startswith("confirm") and args.fault == "clean":
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(worker, [2, 1]))
        worker(0)
    else:
        for k in reversed(range(n)):
            worker(k)
    assert tree(root) == original
    slots = [base / f"dataset_v30_shard{i:03d}" for i in range(n)]
    if args.fault == "swap":
        exchange(slots[0], slots[-1])
    if args.fault == "missing":
        (slots[-1] / "shard_manifest.json").rename(base / "held-out-manifest")
    checks["slots"] = []
    for slot in slots:
        path = slot / "shard_manifest.json"
        if path.exists():
            manifest = json.loads(path.read_text())
            checks["slots"].append(
                [manifest[k] for k in ("shard_id", "num_shards", "episode_start", "episode_end")]
            )
        else:
            checks["slots"].append(None)
    args_pool = ["--num-shards", str(n), "--pool-only"]
    if args.fault == "both":
        args_pool.extend(["--shard-id", "0"])
    before = [tree(slot) for slot in slots]
    code = convert("pool", root, *args_pool)
    checks["source_intact"] = tree(base / "dataset_old" if not code else root) == original
    checks["workers_intact"] = before == [tree(slot) for slot in slots]
    checks["swapped"] = (base / "dataset_old").exists()
    checks["stage_exists"] = (base / "dataset_v30").exists()
    if not code:
        inspect("pool", root)
    else:
        checks["error"] = (base / "pool.log").read_text().splitlines()[-1].replace(str(base), "TEMP")
    assert tree(source) == original and checks["source_intact"]
    assert digest(cli) == checks["converter_sha256"]
    (base / "result.json").write_text(json.dumps(checks, indent=2, sort_keys=True) + "\n")
    print(json.dumps(checks, sort_keys=True), flush=True)
    if args.fault == "clean":
        assert code == 0 and checks["swapped"] and checks["workers_intact"]
        assert all(
            not r["issues"] and r["rows_read"] == len(labels["rows"]) for r in checks["readers"].values()
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for part in ["code", "out", "fixtures", "harness"]:
        parser.add_argument("--" + part, required=True, type=Path)
    parser.add_argument("--case", required=True, choices=FIXTURES)
    parser.add_argument("--fault", default="clean", choices=["clean", "missing", "stale", "swap", "both"])
    run(parser.parse_args())
