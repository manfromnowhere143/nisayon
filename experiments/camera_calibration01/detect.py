"""Capture every assigned image and corner-detection outcome once."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import cv2
import numpy as np


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    manifest_raw = (args.input / "manifest.json").read_bytes()
    manifest = json.loads(manifest_raw)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "detect-at-execution.py").write_bytes(Path(__file__).read_bytes())
    cv2.setNumThreads(1)
    records = []
    sizes = set()
    for index, row in enumerate(manifest["images"]):
        raw = (args.input / row["name"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("assigned image changed")
        start = time.perf_counter_ns()
        gray = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE)
        if gray is None:
            raise ValueError("assigned image cannot be decoded")
        size = (gray.shape[1], gray.shape[0])
        sizes.add(size)
        flags = cv2.CALIB_CB_NORMALIZE_IMAGE | cv2.CALIB_CB_EXHAUSTIVE | cv2.CALIB_CB_ACCURACY
        ok, corners = cv2.findChessboardCornersSB(gray, (9, 6), flags=flags)
        records.append(
            {
                "id": row["name"],
                "image_sha256": row["sha256"],
                "fold": index % 3,
                "status": "detected" if ok else "not_detected",
                "size": list(size),
                "corners": corners.reshape(-1, 2).tolist() if ok else None,
                "decode_and_detection_ms": (time.perf_counter_ns() - start) / 1e6,
            }
        )
    if len(sizes) != 1:
        raise ValueError("one declared image size required")
    packet = {
        "schema": "nisayon.camera_calibration01.corners.v1",
        "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "opencv": cv2.__version__,
        "detector": "findChessboardCornersSB",
        "grid": [9, 6],
        "square_spacing": 1.0,
        "unit": "unqualified_target_square",
        "imager_size": list(next(iter(sizes))),
        "images": records,
    }
    (args.out / "corners.json").write_text(json.dumps(packet, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {"assigned": len(records), "detected": sum(x["status"] == "detected" for x in records)}
        )
    )


if __name__ == "__main__":
    main()
