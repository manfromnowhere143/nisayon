"""An ordinary set comparison using only contemporaneous direct Lift trials.

Given already validated full records, ignore the search, its path intervals
and its answers. Check each claimed possibility with half-open integer bounds.
A reading affects the one-time choice only. It never perturbs the robot.
"""

import argparse
import json
from fractions import Fraction
from pathlib import Path

from nisayon.engine.lift_direct import PLAN, SCHEMA, Panel, direct

__all__ = ["PLAN", "SCHEMA", "Panel", "direct"]


def _number(raw):
    try:
        return Fraction(raw)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("expected an exact fraction or decimal") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--reading", type=_number)
    parser.add_argument("--error", type=_number)
    args = parser.parse_args()
    if (args.reading is None) != (args.error is None) or (
        args.error is not None and args.error < 0
    ):
        parser.error("supply a reading and a nonnegative error together")
    try:
        panel = direct(args.bundle, args.sha256)
    except (KeyError, TypeError, IndexError, ValueError, OSError) as exc:
        parser.error(f"cannot verify direct trials ({exc})")
    result = panel.boundary() if args.reading is None else panel.decide(args.reading, args.error)
    print(
        json.dumps(
            {
                "sha256": args.sha256,
                "trials": panel.count,
                "scope": "direct checks only, simulated Lift, 32 exposed resets, copied scalar",
                "deployment_decision": "unresolved",
                **result,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
