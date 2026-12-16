"""Check the measured services or inspect one receiver decision without native libraries."""

import argparse
import json
from pathlib import Path

from nisayon.engine.io import file_digest, write_json

from .reader import Archive
from .review import assess, check_repeat, published
from .score import summarize


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--trial", type=int)
    cli.add_argument("--tick", type=int)
    cli.add_argument(
        "--acquisition", nargs=4, metavar=("FOLDER", "INDEX_SHA256", "WITNESS", "WITNESS_SHA256")
    )
    cli.add_argument(
        "--repeat", nargs=4, type=Path, metavar=("REPLAY", "CALENDAR", "LOSSES", "REFINE")
    )
    cli.add_argument("--out", type=Path, help="Write to a new file")
    args = cli.parse_args()
    if args.tick is not None and args.trial is None:
        cli.error("--tick requires --trial")
    if args.repeat:
        if args.trial is not None or args.acquisition:
            cli.error("--repeat checks the entire published study")
        check_repeat(*args.repeat)
    if args.trial is not None or args.acquisition:
        archive = Archive.open(*args.acquisition) if args.acquisition else Archive.published()
        if args.trial is None:
            value = assess(archive)
        elif args.tick is None:
            value = summarize(archive.read(args.trial)[0])
        else:
            value = archive.interval(args.trial, args.tick)
    else:
        value = published()
    if args.out:
        write_json(args.out, value)
        print(file_digest(args.out))
    elif args.trial is not None:
        print(json.dumps(value, indent=2, allow_nan=False))
    else:
        print("Condition    Route     Ready at focus   Task   Both")
        for r in value["grid"]:
            print(
                f"{r['challenge']:<12} {r['route']:<9} {r['ready']}/{r['reached']:<14} "
                f"{r['task']}/3    {r['joint']}/3"
            )
        print(value["counts"], "paired development only")
        print("Advance direct access:", value["advance"], "Promote:", value["promote"])


if __name__ == "__main__":
    main()
