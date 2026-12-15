"""Read-only CLI for captured UR telemetry and bounded measurement records."""

import argparse
import json
import os
import stat
from pathlib import Path

from nisayon.engine.io import write_json
from nisayon.instrumentation.repeatability import MAX_PACKET_BYTES, audit_repeatability
from nisayon.instrumentation.rtde import MAX_BYTES, audit_rtde_csv


def _read(path: Path, limit: int) -> bytes:
    # O_NONBLOCK avoids hanging on a FIFO before checking its type.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("capture must be a regular file")
        return stream.read(limit + 1)


def main() -> None:
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument("capture", type=Path)
    app.add_argument("--kind", choices=("rtde", "repeatability", "planar", "hold"), default="rtde")
    app.add_argument("--period-ns", type=int)
    app.add_argument("--tolerance-ns", type=int)
    app.add_argument("--require-field", action="append", default=[])
    app.add_argument("--out", type=Path)
    app.add_argument("--contract-sha256", help="trusted planar or hold contract digest")
    app.add_argument("--capture-sha256", help="trusted planar or hold input file digest")
    app.add_argument("--verify-report", type=Path, help="check a saved planar or hold report")
    args = app.parse_args()
    try:
        if args.kind == "rtde" and (args.period_ns is None or args.tolerance_ns is None):
            raise ValueError("RTDE requires --period-ns and --tolerance-ns")
        if args.kind != "rtde" and (
            args.period_ns is not None or args.tolerance_ns is not None or args.require_field
        ):
            raise ValueError(f"RTDE timing and field flags do not apply to {args.kind}")
        if args.kind in ("planar", "hold"):
            if not args.contract_sha256 or not args.capture_sha256:
                raise ValueError(
                    f"{args.kind} review requires --contract-sha256 and --capture-sha256"
                )
        elif any(
            v is not None for v in (args.contract_sha256, args.capture_sha256, args.verify_report)
        ):
            raise ValueError("pins and --verify-report require --kind planar or hold")
        if args.out and args.out.resolve() == args.capture.resolve():
            raise ValueError("output must differ from capture")
        raw = _read(args.capture, MAX_BYTES if args.kind == "rtde" else MAX_PACKET_BYTES)
        if args.kind in ("planar", "hold"):
            if args.kind == "hold":
                from nisayon.instrumentation.hold import audit_hold, verify_hold

                audit, verify = audit_hold, verify_hold
            else:
                from nisayon.instrumentation.planar import audit_planar, verify_planar

                audit, verify = audit_planar, verify_planar

            saved = _read(args.verify_report, MAX_PACKET_BYTES) if args.verify_report else None
            pins = dict(contract_sha256=args.contract_sha256, capture_sha256=args.capture_sha256)
            try:
                report = audit(raw, **pins) if saved is None else verify(raw, saved, **pins)
            except ValueError as error:
                report = {
                    "status": "invalid",
                    "errors": [str(error)],
                    "physical_decision": "unresolved",
                }
        elif args.kind == "repeatability":
            report = audit_repeatability(raw)
        else:
            report = audit_rtde_csv(
                raw,
                period_ns=args.period_ns,
                tolerance_ns=args.tolerance_ns,
                required_fields=tuple(args.require_field),
            )
        if args.out:
            write_json(args.out, report)
        print(json.dumps(report, indent=2))
        raise SystemExit(
            0
            if report["status"]
            in {"within_declared_interval", "within_declared_bounds", "plan_sufficient"}
            else 1
        )
    except (OSError, ValueError) as exc:
        app.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
