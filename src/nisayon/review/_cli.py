"""Installed diagnostics, study discovery and portable review."""

import argparse
import json
import platform
import re
import sys
from importlib import metadata
from pathlib import Path

from nisayon import __version__

from . import ReviewError, discover, identify, review, review_change


def add_arguments(sub: argparse._SubParsersAction) -> None:
    search = sub.add_parser("discover", help="Find installed commands and source examples")
    search.add_argument("terms", nargs="*")
    search.add_argument("--json", action="store_true")
    read = sub.add_parser(
        "review",
        help="Identify or reassess a portable packet",
        description=(
            "Supply a trusted digest for reassessment. Identification checks the envelope only. "
            "Study results can include rejected candidates even on exit 0."
        ),
    )
    read.add_argument("packet", type=Path)
    read.add_argument(
        "--identify", action="store_true", help="Check transport and list requirements only"
    )
    read.add_argument(
        "--change",
        action="store_true",
        help="Check a whole change from its receipt.json and linked records, including confirmation",
    )
    read.add_argument("--sha256", help="Externally retained archive or receipt SHA-256")
    read.add_argument("--checkpoint", help="External slider or contact campaign checkpoint")
    read.add_argument("--reading", help="Direct Lift scalar as an exact decimal or fraction")
    read.add_argument("--error", help="Direct Lift absolute error as an exact decimal or fraction")


def installed() -> dict:
    """Report packaging metadata only. Do not import optional runtimes."""
    report = dict(
        schema="nisayon.installation.v1",
        version=__version__,
        python=platform.python_version(),
        scope="distribution metadata only",
        ok=False,
    )
    try:
        dist = metadata.distribution("nisayon-workspace")
    except metadata.PackageNotFoundError:
        return {**report, "error": "Missing nisayon-workspace distribution"}
    scripts = sorted(ep.name for ep in dist.entry_points if ep.group == "console_scripts")
    profiles: dict[str, dict] = {}
    for requirement in dist.requires or ():
        # The distribution declares exact top-level pins. Preserve unfamiliar
        # requirements as unresolved instead of silently claiming a match.
        match = re.fullmatch(
            r"""([\w.-]+)==([\w.]+)(?:\s*;\s*extra\s*==\s*['"]([\w-]+)['"])?""", requirement
        )
        if not match:
            return {**report, "error": f"Unrecognized requirement {requirement}"}
        name, required, extra = match.groups()
        try:
            found = metadata.version(name)
        except metadata.PackageNotFoundError:
            found = None
        profiles.setdefault(extra or "base", {})[name] = {
            "required": required,
            "found": found,
            "matches": found == required,
        }
    base = profiles.get("base", {})
    ok = (
        dist.version == __version__
        and (3, 12) <= sys.version_info[:2] < (3, 14)
        and {"nisayon", "nisayon-qualify", "nisayon-mcp"}.issubset(scripts)
        and bool(base)
        and all(row["matches"] for row in base.values())
    )
    return {
        **report,
        "distribution": dist.version,
        "entry_points": scripts,
        "profiles": profiles,
        "ok": ok,
    }


def run(args: argparse.Namespace) -> int:
    if args.command == "discover":
        rows = discover(" ".join(args.terms))
        if args.json:
            print(json.dumps(rows, indent=2))
        else:
            print(
                f"Nisayon {__version__} · developer preview · guides are paths in the matching source"
            )
            if not rows:
                print("No match. Run nisayon discover for all entries.")
            for row in rows:
                print(f"{row['name']}  [{row['requires']}]  {row['scope']}")
                if row["command"]:
                    print("  " + row["command"])
                print("  " + row["guide"])
        return 0

    try:
        if args.change:
            if args.identify or any(
                arg is not None for arg in (args.checkpoint, args.reading, args.error)
            ):
                raise ReviewError("invalid_input", "A change requires only its receipt and SHA-256")
            change = review_change(args.packet, expected_sha256=args.sha256)
            print(json.dumps(change, indent=2, allow_nan=False))
            return change["exit_code"]
        if args.identify:
            if any(arg is not None for arg in (args.checkpoint, args.reading, args.error)):
                raise ReviewError("invalid_input", "Identification does not assess evidence")
            print(json.dumps(identify(args.packet, expected_sha256=args.sha256), indent=2))
            return 0
        result = review(
            args.packet,
            expected_sha256=args.sha256,
            checkpoint=args.checkpoint,
            reading=args.reading,
            error=args.error,
        )
        print(json.dumps(result, indent=2, allow_nan=False))
        return result["exit_code"]
    except ReviewError as exc:
        print(
            json.dumps(
                {
                    "schema": "nisayon.review_error.v1",
                    "kind": exc.kind,
                    "error": str(exc),
                    "version": __version__,
                }
            ),
            file=sys.stderr,
        )
        return 2
