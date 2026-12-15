"""Check an installed Nisayon wheel through the SDK and both console scripts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import sysconfig
import zipfile
from importlib.metadata import distribution
from pathlib import Path

import nisayon
from nisayon import qualification as sdk
from nisayon import review
from nisayon.engine.io import decode_json, file_digest, write_json


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check_installation(wheel: Path) -> dict:
    """Compare installed sources and entry point metadata with the supplied local build."""
    dist = distribution("nisayon-workspace")
    root = Path(sysconfig.get_path("purelib")).resolve()
    require(Path(nisayon.__file__).resolve().parent == root / "nisayon", "Expected a wheel install")
    with zipfile.ZipFile(wheel) as package:
        payloads = [
            name
            for name in package.namelist()
            if not name.endswith("/")
            and (name.startswith("nisayon/") or name.endswith(".dist-info/entry_points.txt"))
        ]
        require(
            "nisayon/cli.py" in payloads and "nisayon/qualification/cli.py" in payloads,
            "Both CLI implementations must be in the wheel",
        )
        for name in payloads:
            installed = Path(dist.locate_file(name)).resolve()
            require(
                installed.is_relative_to(root) and installed.read_bytes() == package.read(name),
                f"Installed file differs from the wheel: {name}",
            )
    return {
        "wheel_sha256": file_digest(wheel),
        "version": dist.version,
        "compared_files": len(payloads),
        "python": platform.python_version(),
        "platform": platform.platform(),
    }


def prove(wheel: Path, out: Path) -> dict:
    root = out.absolute()
    root.mkdir(parents=True, exist_ok=False)
    installation = check_installation(wheel)
    commands = Path(sysconfig.get_path("scripts"))
    env = {
        k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV")
    }
    calls = []

    def invoke(name, *args, code=0, decision=None):
        executable = Path(sys.executable) if name == "python" else commands / name
        run = subprocess.run(
            [executable, *map(str, args)], cwd=root, env=env, capture_output=True, timeout=120
        )
        log = root / "calls" / f"{len(calls):02}"
        log.mkdir(parents=True)
        (log / "stdout").write_bytes(run.stdout)
        (log / "stderr").write_bytes(run.stderr)
        call = {"command": name, "args": list(map(str, args)), "exit": run.returncode}
        write_json(log / "call.json", call)
        require(run.returncode == code, f"Unexpected exit for {call}, see {log}")
        if code == 2:
            require(not run.stdout, "Invocation error emitted a result on stdout")
            result = decode_json(run.stderr)
            require(set(result) == {"error"} and result["error"], "Expected a JSON error")
        else:
            result = decode_json(run.stdout)
        if decision:
            require(result["software_decision"] == decision, f"Wrong decision for {call}")
            require(result["deployment_decision"] == "unresolved", "Unexpected deployment verdict")
            call["software_decision"] = decision
        calls.append(call)
        return result

    require(
        invoke("nisayon", "doctor", "--installed", "--json")["ok"], "Wrong installed dispatchers"
    )
    entries = invoke("nisayon", "discover", "--json", "--details")
    require(entries == review.catalog(), "CLI and SDK catalogs differ")
    for name, expected in (("lift", "reject"), ("hold", "unresolved"), ("ricci", "keep_default")):
        report = invoke("nisayon", "study", name, "--json")
        require(report == review.study(name), f"Bundled study differs for {name}")
        require(
            report["decision"] == expected and report["deployment"] == "unresolved",
            f"Unexpected conclusion for {name}",
        )
    cli = "nisayon-qualify"
    invoke(cli, "example", "owner")
    case = sdk.CaseSpec.read(root / "owner/case.json")
    example = invoke("python", "-I", "owner/sdk_example.py", "--out", "sdk", decision="adopt")
    require(example["portable_review"] == "verified", "SDK example review failed")
    bad, unknown, invalid = (case.record() for _ in range(3))
    bad["targets"]["candidate"]["callable"] = "wrong_sign"
    unknown["premises"]["environment"] = None
    invalid["contract"]["kind"] = []
    for key, value in (("wrong", bad), ("unknown", unknown), ("invalid", invalid)):
        write_json(root / f"{key}.json", value)

    for command in ("nisayon", cli):
        for path, verdict, code in (
            ("owner/case.json", "adopt", 0),
            ("wrong.json", "reject", 1),
            ("unknown.json", "unresolved", 3),
            ("invalid.json", None, 2),
        ):
            folder = f"{command}-{verdict or 'invalid'}"
            result = invoke(
                command,
                "qualify",
                path,
                "--project",
                "owner",
                "--out",
                folder,
                code=code,
                decision=verdict,
            )
            if verdict is None:
                require(not (root / folder).exists(), "Invalid invocation started a workflow")
                continue
            assessment = sdk.inspect_run(
                root / folder / "run", expected_plan_sha256=result["plan_sha256"]
            )
            require(assessment.decision == verdict, "SDK and command disagree")
            reviewed = sdk.inspect_bundle(
                root / folder / "review.nisayon.zip", expected_sha256=result["bundle_sha256"]
            )
            require(
                reviewed["review_status"] == "verified"
                and reviewed["software_decision"] == verdict,
                "Portable SDK review disagrees",
            )
    saved = root / "nisayon-adopt/result.json"
    prior = saved.read_bytes()
    invoke(
        cli, "qualify", "owner/case.json", "--project", "owner", "--out", "nisayon-adopt", code=2
    )
    require(saved.read_bytes() == prior, "Existing result changed")
    shutil.copytree(root / "nisayon-adopt/run", root / "incomplete")
    (root / "incomplete/seal.json").unlink()
    (root / "owner").rename(root / "owner-unavailable")
    invoke(cli, "inspect", "incomplete", code=3, decision="unresolved")
    archive = "nisayon-adopt/review.nisayon.zip"
    pin = decode_json(prior)["bundle_sha256"]
    invoke(cli, "review", archive, "--sha256", pin, decision="adopt")
    invoke(cli, "review", archive, "--sha256", hashlib.sha256(b"wrong").hexdigest(), code=2)
    receipt = {
        "schema": "nisayon.installed-qualification.v1",
        **installation,
        "calls": calls,
        "status": "passed",
        "scope": "Installed software on exposed normalization vectors. Deployment stays unresolved.",
    }
    write_json(root / "receipt.json", receipt)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(prove(args.wheel, args.out), indent=2))
