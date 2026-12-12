"""Exercise the current CLI on an exposed software case, including adverse outcomes."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def prove(root: Path) -> dict:
    started = time.monotonic()
    root.mkdir(parents=True, exist_ok=False)
    calls = []

    def cli(*args: object, expected: int = 0) -> dict:
        command = [sys.executable, "-m", "nisayon.qualification.cli", *map(str, args)]
        run = subprocess.run(command, capture_output=True, text=True, timeout=60)
        calls.append(
            {
                "argv": command,
                "exit_status": run.returncode,
                "stdout": run.stdout,
                "stderr": run.stderr,
            }
        )
        if run.returncode != expected:
            raise RuntimeError(f"Unexpected exit {run.returncode}: {run.stdout}{run.stderr}")
        return json.loads(run.stdout or run.stderr)

    owner = root / "owner"
    cli("example", owner)
    case_path = owner / "case.json"
    for name, expected in (("valid", 0), ("wrong-candidate", 1)):
        if name == "wrong-candidate":
            case = json.loads(case_path.read_text())
            case["targets"]["candidate"]["callable"] = "wrong_sign"
            case_path.write_text(json.dumps(case, indent=2) + "\n")
        plan = root / f"{name}-plan.json"
        store = root / name
        cli(
            "plan",
            case_path,
            "--project",
            owner,
            "--out",
            store,
            "--plan",
            plan,
            "--python",
            sys.executable,
        )
        result = cli("run", plan, expected=expected)
        if result["software_decision"] != ("adopt" if expected == 0 else "reject"):
            raise RuntimeError("The software decision does not match the exposed case")
        if result["deployment_decision"] != "unresolved":
            raise RuntimeError("Software evidence cannot grant deployment acceptance")
        cli("inspect", store, expected=expected)

    archive = root / "review.nisayon.zip"
    cli("export", root / "valid", "--out", archive)
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    owner.rename(root / "owner-unavailable")
    review = cli("review", archive, "--sha256", archive_sha)
    if review["software_decision"] != "adopt" or review["deployment_decision"] != "unresolved":
        raise RuntimeError("Portable review changed the scoped decision")

    incomplete = root / "missing-evidence"
    shutil.copytree(root / "valid", incomplete)
    (incomplete / "seal.json").unlink()
    refusal = cli("inspect", incomplete, expected=3)
    if refusal["software_decision"] != "unresolved":
        raise RuntimeError("Missing evidence must withhold the software decision")
    receipt = {
        "schema": "nisayon.reviewer-proof.v1",
        "status": "passed",
        "software_positive": "adopt",
        "wrong_candidate": "reject",
        "missing_seal": "unresolved",
        "portable_review_without_owner_source": "adopt",
        "deployment_decision": "unresolved",
        "scope": "Two exposed pure-Python probes; no learned policy, simulation or hardware result",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "elapsed_seconds": time.monotonic() - started,
        "archive_bytes": archive.stat().st_size,
        "archive_sha256": archive_sha,
        "calls": calls,
    }
    (root / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return {key: value for key, value in receipt.items() if key != "calls"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, help="New directory for retained proof and command receipt"
    )
    args = parser.parse_args()
    if args.out is None:
        with tempfile.TemporaryDirectory(prefix="nisayon-review-") as temporary:
            result = prove(Path(temporary) / "proof")
    else:
        result = prove(args.out.resolve())
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
