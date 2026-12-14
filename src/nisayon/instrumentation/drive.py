"""Offline review of measured binary actuator application on a ten-slot grid."""

import argparse
import json
import os
import stat
import sys
import tempfile
from pathlib import Path

from nisayon.engine.contact_rules import pin, require, same
from nisayon.engine.drive_observation import review_drive
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.instrumentation.clocks import MAX_NS, Marker, fit_clock, integer
from nisayon.qualification.bundle import _pack, _read_bundle, _sha
from nisayon.qualification.models import fields

SCHEMA = "nisayon.observed_drive.v1"
LIMIT = 1024 * 1024
CONTEXT = {
    "reset",
    "plant",
    "command",
    "controller",
    "continuation",
    "solver",
    "integration",
    "evaluator",
    "interval",
    "motor",
    "reference_packet",
}
MOMENTS = ("count", "index_sum", "index_square_sum")


def context_identity(context, start_ns, step_ns, reference_uNm):
    """Bind the task table to its plant time window and physical coordinate."""
    return digest(
        {
            "context": context,
            "start_ns": start_ns,
            "step_ns": step_ns,
            "reference_uNm": reference_uNm,
        }
    )


def _clock(spec):
    fields(spec, {"source_clock", "target_clock", "max_drift_ppb", "markers", "jitter_ns"})
    markers = spec["markers"]
    require(isinstance(markers, list) and len(markers) <= 64, "bad marker list")
    return fit_clock(
        tuple(
            Marker(
                **fields(m, {"source_ns", "target_lower_ns", "target_upper_ns", "evidence_sha256"})
            )
            for m in markers
        ),
        source_clock=spec["source_clock"],
        target_clock=spec["target_clock"],
        max_drift_ppb=spec["max_drift_ppb"],
    )


def _labels(table, context):
    fields(table, {"context_sha256", "rows"})
    pin(table["context_sha256"])
    rows = table["rows"]
    require(isinstance(rows, list) and len(rows) <= 1024, "invalid outcome table")
    values = {}
    for row in rows:
        fields(row, {"lost", "outcome", "evidence_sha256"})
        pin(row["evidence_sha256"])
        h = row["lost"]
        require(
            isinstance(h, list)
            and all(type(i) is int and 0 <= i < 10 for i in h)
            and h == sorted(set(h))
            and tuple(h) not in values,
            "invalid or duplicate label",
        )
        require(row["outcome"] in ("supported", "rejected", "unresolved"), "invalid outcome")
        values[tuple(h)] = row["outcome"]
    return values if table["context_sha256"] == context else {}


def _moments(observed, mode):
    fields(observed, set(), set(MOMENTS))
    require(mode in ("none", "historical_exact"), "unknown aggregate mode")
    require(not observed or mode == "historical_exact", "undeclared aggregate")
    for row in observed.values():
        fields(row, {"value", "source_sha256", "assumption"})
        pin(row["source_sha256"])
        require(row["assumption"] == "exact_loss_indices", "unsupported aggregate")
        integer(row["value"], "aggregate")
    return tuple(observed[k]["value"] if k in observed else None for k in MOMENTS)


def assess(contract: bytes, capture: bytes, *, contract_sha256: str, capture_sha256: str) -> dict:
    """Check externally retained byte pins before interpreting either record."""
    require(max(len(contract), len(capture)) <= LIMIT, "oversized input")
    same(_sha(contract), pin(contract_sha256), "contract pin mismatch")
    same(_sha(capture), pin(capture_sha256), "capture pin mismatch")
    spec = fields(
        decode_json(contract),
        {
            "schema",
            "context",
            "start_ns",
            "step_ns",
            "powered_ends",
            "channel",
            "reference_uNm",
            "tolerance_uNm",
            "between_samples",
            "clock",
            "sample_ns",
            "max_inversions",
            "aggregates",
            "labels",
        },
    )
    raw = fields(
        decode_json(capture),
        {
            "context_sha256",
            "channel",
            "origin",
            "source_sha256",
            "clock_id",
            "samples",
            "moments",
            "availability",
            "timestamp",
            "unit",
        },
    )
    same(spec["schema"], SCHEMA, "unsupported contract")
    ctx = fields(spec["context"], CONTEXT)
    integer(ctx["interval"], "interval")
    integer(ctx["motor"], "motor")
    for name in CONTEXT - {"interval", "motor"}:
        pin(ctx[name])
    key = context_identity(ctx, spec["start_ns"], spec["step_ns"], spec["reference_uNm"])
    same(raw["context_sha256"], key, "capture outside contract context")
    require(raw["origin"] in ("simulation", "synthetic", "recorded"), "unknown capture provenance")
    same(raw["unit"], "uNm", "expected integer micronewton metres")
    same(raw["timestamp"], "sample_instant_ns", "receipt time is not sample time")
    same(raw["channel"], spec["channel"], "wrong observation channel")
    require(raw["channel"] in ("joint_drive", "force_balance"), "unsupported observation channel")
    reference = integer(spec["reference_uNm"], "reference_uNm", -MAX_NS, MAX_NS)
    tolerance = integer(spec["tolerance_uNm"], "tolerance_uNm")
    require(abs(reference) > 2 * tolerance, "overlapping measurement bands")
    labels = _labels(spec["labels"], key)
    moments = _moments(raw["moments"], spec["aggregates"])
    rows = raw["samples"]
    require(isinstance(rows, list) and 1 <= len(rows) <= 10, "invalid sample count")
    samples = []
    outside = False
    times = []
    for row in rows:
        fields(row, {"at_ns", "effort_uNm"})
        times.append(integer(row["at_ns"], "at_ns"))
        v = row["effort_uNm"]
        if v is None:
            samples.append(None)
        else:
            integer(v, "effort_uNm", -MAX_NS, MAX_NS)
            outside |= min(abs(v), abs(v - reference)) > tolerance
            samples.append(abs(v) <= tolerance)
    same(times, spec["sample_ns"], "missing, reordered or moved sample")
    report = {
        "contract_sha256": contract_sha256,
        "capture_sha256": capture_sha256,
        "context_sha256": key,
        "origin": raw["origin"],
        "source_sha256": pin(raw["source_sha256"]),
        "labels_sha256": digest(spec["labels"]),
        "assumptions": {
            "channel": spec["channel"],
            "motor": ctx["motor"],
            "reference_uNm": reference,
            "start_ns": spec["start_ns"],
            "step_ns": spec["step_ns"],
            "model": "common_binary_interruption_ten_slots",
            "between_samples": spec["between_samples"],
            "powered_ends": spec["powered_ends"],
            "moments": list(moments),
            "max_inversions": spec["max_inversions"],
            "tolerance_uNm": tolerance,
            "additional_measurement": "exact synchronized application in each listed slot",
        },
    }

    def blocked(reason):
        return {
            **report,
            "outcome": "unresolved",
            "reasons": [reason],
            "compatible": None,
            "alignments": None,
            "witness": None,
            "additional_exact_slots": None,
            "same_clock": None,
        }

    require(
        raw["availability"] in ("available", "shared_failure", "unavailable"),
        "unknown source status",
    )
    if raw["availability"] != "available":
        return blocked(raw["availability"])
    if spec["between_samples"] != "constant_binary_per_slot":
        return blocked("unsupported_between_samples")
    if outside:
        return blocked("unsupported_partial_or_out_of_band")
    if spec["clock"] is None:
        return blocked("unbounded_timing")
    clock = _clock(spec["clock"])
    same(raw["clock_id"], clock.source_clock, "wrong clock session")
    report["calibration_sha256"] = clock.calibration_sha256
    report["assumptions"]["jitter_ns"] = spec["clock"]["jitter_ns"]
    result = review_drive(
        tuple(samples),
        sample_ns=tuple(times),
        clock=clock,
        start_ns=spec["start_ns"],
        step_ns=spec["step_ns"],
        outcomes=labels,
        powered_ends=spec["powered_ends"],
        moments=moments,
        max_inversions=spec["max_inversions"],
        jitter_ns=spec["clock"]["jitter_ns"],
    )
    if spec["labels"]["context_sha256"] != key:
        result["reasons"].append("wrong_label_context")
    return {**report, **result}


def review_packet(path: Path, expected_sha256: str):
    index, files, actual = _read_bundle(path, schema=SCHEMA, identity_field="contract_sha256")
    same(actual, pin(expected_sha256), "archive pin mismatch")
    fields(files, {"assessment.json", "evidence/contract.json", "evidence/capture.json"})
    report = assess(
        files["evidence/contract.json"],
        files["evidence/capture.json"],
        contract_sha256=index["contract_sha256"],
        capture_sha256=index["files"]["evidence/capture.json"]["sha256"],
    )
    require(
        files["assessment.json"] == canonical_bytes(report),
        "saved verdict disagrees with recomputation",
    )
    return report


def export(
    path: Path, contract: bytes, capture: bytes, *, contract_sha256: str, capture_sha256: str
):
    report = assess(
        contract, capture, contract_sha256=contract_sha256, capture_sha256=capture_sha256
    )
    files = {
        "evidence/contract.json": contract,
        "evidence/capture.json": capture,
        "assessment.json": canonical_bytes(report),
    }
    index = {
        "schema": SCHEMA,
        "contract_sha256": contract_sha256,
        "files": {k: {"sha256": _sha(v), "bytes": len(v)} for k, v in files.items()},
    }
    data = _pack({"bundle.json": canonical_bytes(index), **files})
    sha = _sha(data)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        candidate = Path(folder) / "drive.nisayon.zip"
        candidate.write_bytes(data)
        review_packet(candidate, sha)
        os.link(candidate, path)
    return sha


def _read(path):
    with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)), "rb") as stream:
        require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "expected a regular file")
        return stream.read(LIMIT + 1)


def example(folder: Path):
    """Write the six development records to a new directory, with their byte pins."""
    demo = decode_json(Path(__file__).with_name("drive_example.json").read_bytes())
    captures = fields(
        demo["captures"], {"ambiguous", "fall", "complete", "partial", "missing", "invalid"}
    )
    folder.mkdir()
    pins = {}
    for key, value in {"contract": demo["contract"], **captures}.items():
        data = canonical_bytes(value)
        (folder / (key + ".json")).write_bytes(data)
        pins[key] = _sha(data)
    (folder / "pins.json").write_bytes(canonical_bytes(pins))
    return pins


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("example").add_argument("folder", type=Path)
    raw = sub.add_parser("review")
    raw.add_argument("contract", type=Path)
    raw.add_argument("capture", type=Path)
    raw.add_argument("--contract-sha256", required=True)
    raw.add_argument("--capture-sha256", required=True)
    raw.add_argument("--export", type=Path)
    archive = sub.add_parser("inspect")
    archive.add_argument("packet", type=Path)
    archive.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        if args.action == "example":
            print(json.dumps(example(args.folder), indent=2))
            return 0
        if args.action == "inspect":
            report = review_packet(args.packet, args.sha256)
        else:
            a, b = _read(args.contract), _read(args.capture)
            pins = {"contract_sha256": args.contract_sha256, "capture_sha256": args.capture_sha256}
            report = assess(a, b, **pins)
            if args.export:
                report["archive_sha256"] = export(args.export, a, b, **pins)
    except (ValueError, TypeError, OverflowError, IndexError, KeyError) as exc:
        report = {"outcome": "invalid", "reasons": [str(exc)]}
    except OSError as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    return int(report["outcome"] == "invalid")


if __name__ == "__main__":
    sys.exit(main())
