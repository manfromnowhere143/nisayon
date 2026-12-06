"""Substitute real MP4 contents while keeping metadata and frame counts fixed."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import av
from lerobot.configs.video import RGBEncoderConfig
from lerobot.datasets.video_utils import encode_video_frames
from native_case import CAMERAS, FPS, inspect
from PIL import Image


def decode(path: Path) -> list:
    with av.open(str(path)) as container:
        return [frame.to_ndarray(format="rgb24") for frame in container.decode(video=0)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.result.exists():
        raise ValueError("Refusing to replace a control or result")
    source_path = args.source / "source-manifest.json"
    source = json.loads(source_path.read_text())
    baseline = inspect(args.dataset, source)
    if baseline["issues"]:
        raise ValueError("Control requires an admitted, unchanged dataset")
    records = []
    for mode in ("wrong_frame", "wrong_camera", "wrong_episode"):
        root = args.output / mode
        shutil.copytree(args.dataset, root)
        video = sorted((root / "videos" / CAMERAS[0]).glob("*/*.mp4"))[0]
        before = decode(video)
        if mode == "wrong_camera":
            camera = root / "videos" / CAMERAS[1] / video.parent.name / video.name
            shutil.copyfile(camera, video)
            changed = list(range(len(before)))
        else:
            altered = list(before)
            if mode == "wrong_frame":
                altered[0], altered[1] = altered[1], altered[0]
                changed = [0, 1]
            else:
                # The first packed file contains the first two source episodes.
                altered[0] = before[source["lengths"][0]]
                changed = [0]
            frames = args.output / (mode + "-frames")
            frames.mkdir()
            for index, pixels in enumerate(altered):
                Image.fromarray(pixels).save(frames / f"frame-{index:06d}.png")
            video.unlink()
            encode_video_frames(
                frames,
                video,
                FPS,
                RGBEncoderConfig(vcodec="h264", pix_fmt="yuv420p", crf=0, g=1),
                encoder_threads=1,
            )
        after = decode(video)
        if len(before) != len(after):
            raise ValueError("Negative control changed frame count")
        observed = inspect(root, source)
        detected = {
            issue["index"] for issue in observed["issues"] if issue["kind"] == "video_identity"
        }
        passed = set(changed).issubset(detected) and observed["rows_read"] == len(source["rows"])
        records.append(
            {
                "control": mode,
                "modified_video": str(video),
                "changed_indices": changed,
                "frames_before": len(before),
                "frames_after": len(after),
                "consumer": observed,
                "detected_expected_substitutions": passed,
            }
        )
    result = {
        "source_manifest_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "baseline": baseline,
        "controls": records,
        "status": "supported"
        if all(x["detected_expected_substitutions"] for x in records)
        else "failed",
    }
    args.result.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": result["status"], "controls": len(records)}))
    raise SystemExit(0 if result["status"] == "supported" else 1)


if __name__ == "__main__":
    main()
