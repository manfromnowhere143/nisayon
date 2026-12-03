"""Execute the two reviewed source variants through the existing bounded runner."""

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from nisayon.engine.io import decode_json

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(frozen: Path, expected: str, output: Path, python: Path):
    if digest(frozen / "freeze.json") != expected:
        raise ValueError("freeze identity differs")
    freeze = decode_json((frozen / "freeze.json").read_bytes())
    # Validate every variant before either executes.
    for variant in ("legacy", "candidate"):
        protocol = frozen / f"{variant}-protocol.json"
        binding = freeze["variants"][variant]
        if digest(protocol) != binding["protocol_sha256"]:
            raise ValueError("protocol identity differs")
        source = frozen / variant / "experiments/ricci_brain01"
        actual = {
            str(p.relative_to(source)): digest(p)
            for p in source.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        }
        if actual != binding["producer_files"]:
            raise ValueError("producer identity differs")
    output.mkdir(parents=True, exist_ok=False)
    for variant in ("legacy", "candidate"):
        env = dict(os.environ)
        env.update(
            PYTHONPATH=os.pathsep.join(
                (str(frozen / variant / "experiments/ricci_brain01"), str(ROOT), str(ROOT / "src"))
            ),
            OPENBLAS_NUM_THREADS="1",
            VECLIB_MAXIMUM_THREADS="1",
            OMP_NUM_THREADS="1",
        )
        command = [
            str(python),
            "-m",
            "experiments.ricci_brain02.campaign",
            str(frozen / f"{variant}-protocol.json"),
            "--sha256",
            freeze["variants"][variant]["protocol_sha256"],
            "--out",
            str(output / variant),
        ]
        start = time.perf_counter()
        with (output / f"{variant}.log").open("w") as log:
            result = subprocess.run(
                command,
                cwd=ROOT,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=1100,
                check=False,
            )
        receipt = {
            "command": command,
            "elapsed_s": time.perf_counter() - start,
            "returncode": result.returncode,
            "freeze_sha256": expected,
            "runner_sha256": digest(Path(__file__)),
            "scientific_acceptance": "not_assessed",
        }
        (output / f"{variant}-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        print(json.dumps(receipt), flush=True)
        if result.returncode:
            raise RuntimeError(f"{variant} execution failed; partial output retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    args = parser.parse_args()
    # Preserve the venv entry path; resolving its interpreter symlink loses it.
    execute(args.frozen.resolve(), args.sha256, args.out.resolve(), args.python.absolute())
