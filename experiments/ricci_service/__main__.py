"""Inspect a checked interval or the earliest differences between two services."""

import argparse
import json
from dataclasses import asdict

from nisayon.engine.contact_rules import integer

from .reader import differences, read, read_acquisition


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", choices=["N122", "N124", "N125", "N126"])
    cli.add_argument("trial", type=int)
    cli.add_argument("--sensors", choices=["archive", "attested", "replay"], default="archive")
    cli.add_argument(
        "--acquisition",
        nargs=2,
        metavar=("FOLDER", "INDEX_SHA256"),
        help="A separate completed N126 measurement, with its own index digest",
    )
    view = cli.add_mutually_exclusive_group()
    view.add_argument("--tick", type=int)
    view.add_argument("--compare", type=int, metavar="OTHER_TRIAL")
    view.add_argument("--all", action="store_true")
    args = cli.parse_args()
    if args.acquisition and (args.study != "N126" or args.sensors == "attested"):
        cli.error("a separate acquisition requires N126 and archive or replay sensors")

    def inspect(trial):
        if args.acquisition:
            folder, sha = args.acquisition
            return read_acquisition(folder, trial, index_sha256=sha, sensors=args.sensors)
        return read(args.study, trial, sensors=args.sensors)

    history = inspect(args.trial)
    out = dict(
        identity=asdict(history.identity),
        outcome=history.outcome,
        terminal=history.terminal,
        intervals=len(history.rows),
        violations=history.violations,
        setdown_ticks=history.setdown_ticks,
        park_min_m=history.park_min_m,
        inspect_max_error_m=history.inspect_max_error_m,
    )
    if args.tick is not None:
        out["row"] = asdict(history.rows[integer(args.tick, 0, len(history.rows) - 1)])
    elif args.compare is not None:
        other = inspect(args.compare)
        out.update(other=asdict(other.identity), differences=differences(history, other))
    elif args.all:
        out["rows"] = [asdict(row) for row in history.rows]
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
