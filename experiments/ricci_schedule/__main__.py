"""Verify the N128 assessment or inspect one service decision."""

import argparse
import json
from pathlib import Path

from nisayon.engine.io import write_json

from .reader import Reader
from .report import repeat, verify


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--trial", type=int)
    cli.add_argument("--tick", type=int)
    cli.add_argument("--repeat", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if (args.trial is None) != (args.tick is None):
        cli.error("use --trial and --tick together")
    if args.repeat:
        repeat(args.repeat)
    if args.trial is not None:
        record = show = Reader.published().interval(args.trial, args.tick)
    else:
        record = verify()
        show = dict(
            overall=record["overall"],
            phases=record["decision"]["phases"],
            guards=record["decision"]["guards_by_treatment"],
            separate_receiver_pairs=record["decision"]["separate_receiver_pairs"],
        )
    if args.out:
        write_json(args.out, record)
    print(json.dumps(show, indent=2))


if __name__ == "__main__":
    main()
