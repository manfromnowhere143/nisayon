"""Installed diagnostics, study discovery and portable review."""

import argparse
import json
import platform
import re
import sys
from importlib import metadata
from pathlib import Path

from nisayon import __version__

from . import ReviewError, catalog, discover, identify, review, review_change, study
from ._catalog import ACCESS, KINDS
from ._studies import STUDIES


def add_arguments(sub: argparse._SubParsersAction) -> None:
    search = sub.add_parser(
        "discover",
        help="Find commands, SDK symbols, studies and research",
        description="Search by task, Python name or study number. All words must match.",
        epilog="Try nisayon discover ricci, nisayon discover --kind sdk or nisayon study lift.",
    )
    search.add_argument("terms", nargs="*", help="Search terms such as paired resets or N118")
    search.add_argument("--kind", choices=KINDS, help="Filter by interface")
    search.add_argument("--access", choices=ACCESS, help="Filter by execution environment")
    search.add_argument(
        "--all", action="store_true", help="Print the complete list instead of the overview"
    )
    search.add_argument(
        "--details", action="store_true", help="Include kind, access and source guides"
    )
    search.add_argument("--json", action="store_true", help="All matching entries as a JSON array")
    examples = sub.add_parser(
        "study",
        help="Recompute an included result offline",
        description="Read bundled public data. Exit 0 means recomputation succeeded. Read the decision separately.",
        epilog=" · ".join(f"{name}: {spec.title}" for name, spec in STUDIES.items()),
    )
    examples.add_argument("name", metavar="{" + ",".join(STUDIES) + "}")
    examples.add_argument(
        "--json", action="store_true", help="Emit the report, including evidence digest"
    )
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
    bindings = {
        "nisayon": "nisayon.cli:main",
        "nisayon-qualify": "nisayon.qualification.cli:main",
        "nisayon-mcp": "nisayon.mcp_server:main",
    }
    points = [ep for ep in dist.entry_points if ep.group == "console_scripts"]
    scripts = sorted(ep.name for ep in points)
    # A matching name alone also accepts a stale or duplicate dispatcher.
    mismatches = sorted(
        name
        for name, target in bindings.items()
        if [ep.value for ep in points if ep.name == name] != [target]
    )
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
        and not mismatches
        and bool(base)
        and all(row["matches"] for row in base.values())
    )
    return {
        **report,
        "distribution": dist.version,
        "entry_points": scripts,
        "entry_point_mismatches": mismatches,
        "profiles": profiles,
        "ok": ok,
    }


def _discover(args: argparse.Namespace) -> int:
    query = " ".join(args.terms)
    if args.json:
        search = catalog if args.details else discover
        print(json.dumps(search(query, kind=args.kind, access=args.access), indent=2))
        return 0
    rows = catalog(query, kind=args.kind, access=args.access)
    print(f"Nisayon {__version__} · developer preview")
    if not (query or args.kind or args.access or args.all or args.details):
        print("\nStart with an offline result")
        for name, spec in STUDIES.items():
            print(f"  nisayon study {name:<7} {spec.study}   {spec.title}")
        print("\nFind a tool")
        print("  nisayon discover confirmation     Check a software change")
        print("  nisayon discover --kind sdk       Look up a Python interface")
        print("  nisayon discover ricci --details  Separate code, studies and the web viewer")
        print("  nisayon doctor --installed        Check this installation")
        print(f"\n{len(rows)} entries · nisayon discover --all or --json")
        return 0
    if not rows:
        print("No match. Try fewer words or remove a filter. Use nisayon discover --all.")
    for row in rows:
        print(f"\n{row['name']}  [{row['kind']} · {row['access']}]  {row['scope']}")
        print(f"  {row['command']}")
        if row["requires"] != "base" and (
            args.details or row["kind"] not in {"sdk", "research", "study", "web"}
        ):
            print(f"  Requires {row['requires']}")
        if args.details:
            print("  " + row["guide"])
    return 0


def run(args: argparse.Namespace) -> int:
    if args.command == "discover":
        return _discover(args)
    try:
        if args.command == "study":
            report = study(args.name)
            if args.json:
                print(json.dumps(report, indent=2, allow_nan=False))
            else:
                print(f"{report['study']} · {STUDIES[args.name].title}")
                print(f"\n{report['summary']}")
                print(f"Decision   {report['decision']}    Deployment   {report['deployment']}")
                print(f"\n{report['scope']}\n{report['guide']}")
            return 0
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
