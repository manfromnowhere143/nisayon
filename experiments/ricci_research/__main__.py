"""Run or inspect the source-local Ricci research comparison."""

import argparse
import json
from pathlib import Path

from .branches import run_branches
from .g1 import run_cases
from .recovery import recover
from .review import review
from .worker_review import review_worker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser(
        "review", help="verify pinned records and recompute the comparisons"
    )
    check.add_argument(
        "--resume", action="store_true", help="replay all sensor inputs with Brain 01"
    )
    check.add_argument(
        "--contacts", action="store_true", help="resimulate every finger and support assignment"
    )
    check.add_argument("--full", action="store_true", help="include the contact tables")
    run = commands.add_parser("run", help="new native G1 runs, branch checks and timing search")
    run.add_argument("destination", type=Path, help="new directory only")
    args = parser.parse_args()
    try:
        if args.command == "review":
            result = review(resume=args.resume, simulate=args.contacts)
            result["single_worker"] = review_worker()
            if not args.full:
                result["single_worker"].pop("suffixes")
                result.pop("finger")
                result.pop("palms")
            print(json.dumps(result, indent=2))
        else:
            out = args.destination
            out.mkdir(parents=True, exist_ok=False)
            run_cases(out / "g1")
            run_branches(out / "branches", out / "g1")
            recover(out / "recovery")
    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(1, f"Review or execution stopped. {error}\n")


if __name__ == "__main__":
    main()
