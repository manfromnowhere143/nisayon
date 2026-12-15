"""Check documented entry points of a trusted installation in a clean working directory."""

import json
import shlex
import subprocess
import sys
from collections import Counter
from pathlib import Path

from nisayon.review import catalog, discover, study


def run(args: list[str]) -> bytes:
    # Resolve the entry points beside the chosen interpreter, even without activation.
    if args[0] == "python":
        args = [sys.executable, "-I", *args[1:]]
    elif args[0] in {"nisayon", "nisayon-qualify"}:
        args = [str(Path(sys.executable).with_name(args[0])), *args[1:]]
    else:
        raise ValueError(args[0])
    result = subprocess.run(
        args, check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=30
    )
    if result.stderr or not result.stdout:
        raise RuntimeError((args, result.stderr[:200]))
    return result.stdout


def main() -> None:
    rows = catalog()
    if (
        json.loads(run(["nisayon", "discover", "--details", "--json"])) != rows
        or json.loads(run(["nisayon", "discover", "--json"])) != discover()
        or not json.loads(run(["nisayon", "doctor", "--installed", "--json"]))["ok"]
    ):
        raise RuntimeError("Installation or catalog mismatch")
    checks: Counter[str] = Counter()
    for row in rows:
        args = shlex.split(row["command"])
        if row["kind"] == "sdk" and args[:3] == ["python", "-m", "pydoc"]:
            key = "pydoc"
        elif args[-1] == "--help" and args[0] in {"python", "nisayon", "nisayon-qualify"}:
            key = "help"
        elif args == ["python", "-m", "nisayon.lab", "capabilities"]:
            key = "instruments"
        else:
            continue
        run(args)
        checks[key] += 1
    for name in ("lift", "hold", "ricci"):
        if json.loads(run(["nisayon", "study", name, "--json"])) != study(name):
            raise RuntimeError(name)
        checks["studies"] += 1
    print(json.dumps({"entries": len(rows), "checks": checks}))


if __name__ == "__main__":
    main()
