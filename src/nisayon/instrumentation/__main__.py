"""Read-only CLI for previously captured UR telemetry."""

import argparse
import json
import os
import stat
from pathlib import Path

from nisayon.engine.io import write_json
from nisayon.instrumentation.repeatability import MAX_PACKET_BYTES, audit_repeatability
from nisayon.instrumentation.rtde import MAX_BYTES, audit_rtde_csv


def main() -> None:
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument("capture", type=Path)
    app.add_argument("--kind", choices=("rtde", "repeatability"), default="rtde")
    app.add_argument("--period-ns", type=int)
    app.add_argument("--tolerance-ns", type=int)
    app.add_argument("--require-field", action="append", default=[])
    app.add_argument("--out", type=Path)
    args = app.parse_args()
    try:
        if args.kind == "rtde" and (args.period_ns is None or args.tolerance_ns is None):
            raise ValueError("RTDE requires --period-ns and --tolerance-ns")
        if args.kind == "repeatability" and (
            args.period_ns is not None or args.tolerance_ns is not None or args.require_field
        ):
            raise ValueError("RTDE timing and field flags do not apply to repeatability")
        if args.out and args.out.resolve() == args.capture.resolve():
            raise ValueError("output must differ from capture")
        # O_NONBLOCK avoids hanging on a FIFO before its type can be checked.
        with os.fdopen(os.open(args.capture, os.O_RDONLY | os.O_NONBLOCK), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("capture must be a regular file")
            raw = stream.read((MAX_BYTES if args.kind == "rtde" else MAX_PACKET_BYTES) + 1)
        report = (
            audit_repeatability(raw)
            if args.kind == "repeatability"
            else audit_rtde_csv(
                raw,
                period_ns=args.period_ns,
                tolerance_ns=args.tolerance_ns,
                required_fields=tuple(args.require_field),
            )
        )
        if args.out:
            write_json(args.out, report)
        print(json.dumps(report, indent=2))
        raise SystemExit(
            0 if report["status"] in {"within_declared_interval", "within_declared_bounds"} else 1
        )
    except (OSError, ValueError) as exc:
        app.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
