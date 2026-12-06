"""Bounded source-identity check through the upstream converter and dataset reader.

Constructed v2.1 fixtures use native Parquet and LeRobot video writers. Expected
identities and numeric digests are fixed before conversion, never inferred from
the converted episode metadata. No robot, policy, or Hub write is involved.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import traceback
from pathlib import Path

import av
import numpy as np
import pandas as pd
from lerobot.configs.video import RGBEncoderConfig
from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.datasets.video_utils import encode_video_frames, get_video_info
from lerobot.scripts import convert_dataset_v21_to_v30 as convert
from PIL import Image

FPS = 10
CAMERAS = ("observation.images.front", "observation.images.wrist")


def digest(array):
    return hashlib.sha256(np.asarray(array, dtype=np.float32).tobytes()).hexdigest()


def tiles(array):
    """Read interiors of three fixed grayscale tiles, independently of metadata."""
    return np.array([np.median(array[8:24, 32 * i + 8 : 32 * i + 24]) for i in range(3)])


def make_source(root: Path, panel: str, kind: str):
    if root.exists():
        raise ValueError(f"Refusing to replace fixture {root}")
    root.mkdir(parents=True)
    (root / "meta").mkdir()
    confirm = panel == "confirmation"
    lengths = [3, 6, 8, 9, 10] if confirm else [4, 5, 6, 7]
    if kind == "data":
        lengths = [130, 160, 145, 175, 155] if confirm else [140, 150, 160, 170]
    identities = [2, 4, 6, 8, 10] if confirm else [1, 3, 5, 7]
    width = 2048 if kind == "data" else 2
    features = {
        "observation.state": {"dtype": "float32", "shape": [width], "names": None},
        "action": {"dtype": "float32", "shape": [2], "names": None},
        "timestamp": {"dtype": "float32", "shape": [1], "names": None},
        **{
            key: {"dtype": "int64", "shape": [1], "names": None}
            for key in ("index", "frame_index", "episode_index", "task_index")
        },
    }
    rng = np.random.default_rng(5701 if confirm else 3101)
    rows, episodes, statistics, codec_checks = [], [], [], []
    offset = 0
    encoder = RGBEncoderConfig(vcodec="h264", pix_fmt="yuv420p", crf=0, g=1)
    for ep, (length, identity) in enumerate(zip(lengths, identities, strict=True)):
        state = rng.normal(size=(length, width)).astype(np.float32)
        state[:, 0] = identity
        state[:, 1] = np.arange(length)
        action = np.column_stack((np.full(length, identity), np.arange(length))).astype(np.float32)
        timestamp = (np.arange(length) / FPS).astype(np.float32)
        frame = pd.DataFrame(
            {
                "observation.state": list(state),
                "action": list(action),
                "timestamp": timestamp,
                "index": np.arange(offset, offset + length, dtype=np.int64),
                "episode_index": np.full(length, ep, dtype=np.int64),
                "frame_index": np.arange(length, dtype=np.int64),
                "task_index": np.zeros(length, dtype=np.int64),
            }
        )
        path = root / "data/chunk-000" / f"episode_{ep:06d}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_parquet(path, index=False)
        stats = {}
        for key, values in (("observation.state", state), ("action", action)):
            stats[key] = {
                "min": values.min(0).tolist(),
                "max": values.max(0).tolist(),
                "mean": values.mean(0).tolist(),
                "std": values.std(0).tolist(),
                "count": [length],
            }
        for f in range(length):
            rows.append(
                {
                    "index": offset + f,
                    "episode_index": ep,
                    "frame_index": f,
                    "identity": identity,
                    "action": action[f].tolist(),
                    "state_sha256": digest(state[f]),
                    "timestamp": float(timestamp[f]),
                    "episode_from": offset,
                    "episode_to": offset + length,
                }
            )
        if kind == "video":
            size = (256, 256) if confirm else (32, 96)
            for cam, key in enumerate(CAMERAS):
                frames = root / "source-images" / key / str(ep)
                frames.mkdir(parents=True)
                for f in range(length):
                    array = (
                        rng.integers(0, 256, size=(*size, 3), dtype=np.uint8)
                        if confirm
                        else np.zeros((*size, 3), np.uint8)
                    )
                    values = (16 + 16 * identity, 64 + 96 * cam, 16 + 16 * f)
                    for tile, value in enumerate(values):
                        array[:32, 32 * tile : 32 * (tile + 1), :] = value
                    Image.fromarray(array).save(frames / f"frame-{f:06d}.png")
                video = root / "videos/chunk-000" / key / f"episode_{ep:06d}.mp4"
                encode_video_frames(frames, video, FPS, encoder, encoder_threads=1)
                features[key] = {
                    "dtype": "video",
                    "shape": [*size, 3],
                    "names": ["height", "width", "channels"],
                    "info": get_video_info(video),
                }
                with av.open(str(video)) as container:
                    decoded = [x.to_ndarray(format="rgb24") for x in container.decode(video=0)]
                errors = [
                    float(
                        np.max(np.abs(tiles(x) - [16 + 16 * identity, 64 + 96 * cam, 16 + 16 * f]))
                    )
                    for f, x in enumerate(decoded)
                ]
                if len(decoded) != length or max(errors, default=999) > 4:
                    raise ValueError("Source codec identity admission failed")
                codec_checks.append(
                    {"episode": ep, "camera": key, "frames": len(decoded), "max_error": max(errors)}
                )
        episodes.append({"episode_index": ep, "tasks": ["source identity"], "length": length})
        statistics.append({"episode_index": ep, "stats": stats})
        offset += length
    info = {
        "codebase_version": "v2.1",
        "robot_type": "constructed-fixture",
        "fps": FPS,
        "features": features,
        "total_episodes": len(lengths),
        "total_frames": offset,
        "total_tasks": 1,
        "total_chunks": 1,
        "total_videos": len(lengths) * len(CAMERAS) if kind == "video" else 0,
        "video_path": "videos/chunk-{episode_chunk:03d}/{video_key}/episode_{episode_index:06d}.mp4"
        if kind == "video"
        else None,
        "data_path": "data/chunk-{episode_chunk:03d}/episode_{episode_index:06d}.parquet",
        "splits": {"train": f"0:{len(lengths)}"},
    }
    (root / "meta/info.json").write_text(json.dumps(info, indent=2) + "\n")
    for name, data in (
        ("episodes", episodes),
        ("episodes_stats", statistics),
        ("tasks", [{"task_index": 0, "task": "source identity"}]),
    ):
        (root / "meta" / (name + ".jsonl")).write_text("".join(json.dumps(x) + "\n" for x in data))
    manifest = {
        "panel": panel,
        "kind": kind,
        "fps": FPS,
        "lengths": lengths,
        "rows": rows,
        "codec_admission": codec_checks,
        "camera_keys": list(CAMERAS) if kind == "video" else [],
    }
    (root / "source-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return {"source": str(root), "rows": len(rows), "codec_checks": codec_checks}


def inspect(root: Path, source: dict, video_backend: str = "pyav"):
    dataset = LeRobotDataset(
        "nisayon/local-sharding-fixture",
        root=root,
        video_backend=video_backend,
        delta_timestamps={"action": [-1 / FPS, 0, 1 / FPS]},
    )
    issues, checked = [], 0
    if len(dataset) != len(source["rows"]):
        issues.append({"kind": "length", "actual": len(dataset), "expected": len(source["rows"])})
    for row in source["rows"]:
        if row["frame_index"] == 0:
            episode = dataset.meta.episodes[row["episode_index"]]
            actual = [episode["dataset_from_index"], episode["dataset_to_index"]]
            expected = [row["episode_from"], row["episode_to"]]
            if actual != expected:
                issues.append(
                    {
                        "kind": "episode_interval",
                        "episode_index": row["episode_index"],
                        "actual": actual,
                        "expected": expected,
                    }
                )
    for row in source["rows"]:
        idx = row["index"]
        try:
            item = dataset[idx]
            if digest(item["observation.state"].numpy()) != row["state_sha256"]:
                issues.append({"index": idx, "kind": "state_identity"})
            desired = [
                source["rows"][min(max(idx + delta, row["episode_from"]), row["episode_to"] - 1)][
                    "action"
                ]
                for delta in (-1, 0, 1)
            ]
            if not np.array_equal(item["action"].numpy(), np.asarray(desired, np.float32)):
                issues.append(
                    {
                        "index": idx,
                        "kind": "action_history",
                        "actual": item["action"].tolist(),
                        "expected": desired,
                    }
                )
            pad = [
                idx + d < row["episode_from"] or idx + d >= row["episode_to"] for d in (-1, 0, 1)
            ]
            if item["action_is_pad"].tolist() != pad:
                issues.append(
                    {
                        "index": idx,
                        "kind": "action_padding",
                        "actual": item["action_is_pad"].tolist(),
                        "expected": pad,
                    }
                )
            if (
                int(item["episode_index"]) != row["episode_index"]
                or int(item["frame_index"]) != row["frame_index"]
            ):
                issues.append({"index": idx, "kind": "episode_or_frame_label"})
            if abs(float(item["timestamp"]) - row["timestamp"]) > 1e-6:
                issues.append({"index": idx, "kind": "timestamp"})
            for cam, key in enumerate(source["camera_keys"]):
                pixels = item[key].numpy().transpose(1, 2, 0) * 255
                observed = tiles(pixels)
                expected = [16 + 16 * row["identity"], 64 + 96 * cam, 16 + 16 * row["frame_index"]]
                if np.max(np.abs(observed - expected)) > 4:
                    issues.append(
                        {
                            "index": idx,
                            "kind": "video_identity",
                            "camera": key,
                            "observed": observed.tolist(),
                            "expected": expected,
                        }
                    )
            checked += 1
        except Exception as exc:
            issues.append(
                {
                    "index": idx,
                    "kind": "native_read_error",
                    "exception": type(exc).__name__,
                    "message": str(exc),
                }
            )
    return {
        "rows_assigned": len(source["rows"]),
        "rows_read": checked,
        "issues": issues,
        "data_files": len(list((root / "data").glob("*/*.parquet"))),
        "video_files": len(list((root / "videos").glob("*/*/*.mp4"))),
    }


def run(source_root: Path, output: Path, mode: str, shards: int):
    if output.exists():
        raise ValueError(f"Refusing to replace output {output}")
    source = json.loads((source_root / "source-manifest.json").read_text())
    data_limit = 1 if source["kind"] == "data" else 100
    video_limit = 1 if source["panel"] == "confirmation" else 100
    result = {
        "source": str(source_root),
        "output": str(output),
        "mode": mode,
        "shards": shards,
        "data_limit_mb": data_limit,
        "video_limit_mb": video_limit,
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "converter_sha256": hashlib.sha256(Path(convert.__file__).read_bytes()).hexdigest(),
        "source_manifest_sha256": hashlib.sha256(
            (source_root / "source-manifest.json").read_bytes()
        ).hexdigest(),
    }
    try:
        if mode == "sequential":
            data = convert.convert_data(source_root, output, data_limit)
            video = convert.convert_videos(source_root, output, video_limit)
            convert.convert_episodes_metadata(source_root, output, data, video)
            convert.convert_tasks(source_root, output)
            convert.convert_info(source_root, output, data_limit, video_limit)
        else:
            for shard in range(shards):
                convert.convert_dataset_shard(source_root, shard, shards, data_limit, video_limit)
            convert.pool_shards(source_root, output, shards, data_limit, video_limit)
        result["conversion"] = "completed"
        result["consumer"] = inspect(output, source)
        result["status"] = "supported" if not result["consumer"]["issues"] else "failed"
    except Exception as exc:
        result.update(
            status="failed",
            exception=type(exc).__name__,
            message=str(exc),
            traceback=traceback.format_exc(),
        )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["build", "run", "inspect"])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--panel", choices=["development", "confirmation"], default="development")
    parser.add_argument("--kind", choices=["video", "data"], default="video")
    parser.add_argument("--mode", choices=["sequential", "sharded"], default="sequential")
    parser.add_argument("--shards", type=int, default=2)
    parser.add_argument("--video-backend", choices=["pyav", "torchcodec"], default="pyav")
    args = parser.parse_args()
    if args.result.exists():
        raise ValueError(f"Refusing to overwrite result {args.result}")
    if args.operation == "build":
        result = make_source(args.source, args.panel, args.kind)
    elif args.operation == "inspect":
        manifest_path = args.source / "source-manifest.json"
        consumer = inspect(args.output, json.loads(manifest_path.read_text()), args.video_backend)
        result = {
            "mode": "read_existing",
            "source": str(args.source),
            "output": str(args.output),
            "video_backend": args.video_backend,
            "consumer": consumer,
            "source_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "status": "failed" if consumer["issues"] else "supported",
        }
    else:
        result = run(args.source, args.output, args.mode, args.shards)
    args.result.write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {k: v for k, v in result.items() if k not in ("consumer", "traceback", "codec_checks")}
        )
    )
    raise SystemExit(1 if result.get("status") == "failed" else 0)


if __name__ == "__main__":
    main()
