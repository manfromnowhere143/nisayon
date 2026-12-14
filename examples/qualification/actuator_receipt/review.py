"""Cold review of receiver evidence. No native policy, driver or device imports."""

import argparse
import gzip
import io
import json
import sys
import zlib
from pathlib import Path

from examples.qualification.command_delivery.audit import check_prefix, check_sources
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.bundle import MAX_FILE_BYTES, MAX_PAYLOAD_BYTES, _read_bundle
from nisayon.qualification.models import fields

from . import schedule_review
from .audit import audit
from .plan import PERIOD, SCHEMA, plan

FOLDER = (
    Path(__file__).resolve().parents[3] / "docs/experiments/results/actuator-receipt-2026-12-14"
)
PINS = {
    "smoke": "f964c5255be780d32b6801f6726257a253aaa07d416505689d2f22e422335257",
    "natural": "75e29599a02e4d101a9355d7ed17eada347c8ba003285bdc4af2a7ffe53f02e0",
    "stall": "ab3c571dfa9e82d4be6fc3ab725840cc8bbafe8a278dc9379af6c9f0034cc4a8",
    "workload": "b7e4d1e427f2988942a1d9dd8457b4c2938c688048b3ff97a2b319cb48da9f75",
    "boundary": "b621794e5fee1c01cc6acd60466a076a671ce4e0acec0af894b4ddc50234d46b",
}
OUTAGE_PIN = "59ec88f5ab3dc860de61a1853ef8a9efa71e656ad5850ed478232b0e5cf7cf3a"
OUTAGE_INSTALLED = "b72c75bc465a91f76bed80fd31142ed185ff0b04c42b2646c4821d489c41ac6f"
SOURCES = {
    "driver": "15786b2b3a59e2e6be532b8e490c0c71d6ea517fc2be8d75c50b2124a686a62c",
    "route": "e13293ad24074253b638295b3a2e558a18bb73ead0fa925b5ce3c73e9ef3034e",
    "assignment": "cb9268a5c1abbf2ae21aab323725840cfadf312ecfad7103e15b636428c6cd8a",
}


def _match(reference, result, k):
    check_prefix(reference["trial"], result["trial"], k)

    def values(row):
        target = row["rows"][k]
        proposal = target["job"]["proposal"]
        return [
            proposal["torque"],
            proposal["release"],
            proposal["accepted"],
            target["ack"]["backup"],
        ]

    same(values(reference), values(result), "different candidate or fallback at intervention")
    job = result["rows"][k]
    return {
        "through": k,
        "command": digest(values(result)),
        "occupied_releases": (job["reply"] - job["ingress"]["start"] - 1) // PERIOD,
    }


def derive(payload):
    remaining = dict(payload)
    expanded = 0

    def fetch(key):
        nonlocal expanded
        name = "evidence/" + key + ".json"
        if key.endswith(".result"):
            name += ".gz"
        require(name in remaining, "missing receipt")
        data = remaining.pop(name)
        if name.endswith(".gz"):
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
        expanded += len(data)
        require(len(data) <= MAX_FILE_BYTES and expanded <= MAX_PAYLOAD_BYTES, "oversized receipts")
        return decode_json(data)

    spec = fetch("plan")
    phase = spec["phase"]
    if phase == "outage":
        from . import availability

        bindings = spec["bindings"]
        # Both acquisition revisions have identical assignments. The second
        # also cross-checks thread counters and the healthy sensor input.
        require(
            bindings["design"]
            in (
                "7659f77da1886b6f3eac01be74371a31491165bf5f0df5d8e616b7ee71242383",
                "b8fdafe859c6ecda58165f3e96fcabaee43609c2e847fdb19a1befbd43bb21d1",
            ),
            "unknown outage design",
        )
        check_sources(
            bindings,
            driver="4924b50ef9ab575186c57df9cd1712e62eabc351926a624aec6a8ebe88e9fa14",
            route=SOURCES["route"],
            design=bindings["design"],
            schedule="42a92ba07a0033dc5c899cda2fef6a54b842f1df4f731db54761810dafb629b4",
            timing_plan="ac1d1dac6510bbc6bd768af2e8d592a3931fefd06319ef3a92bf6c7770c11286",
        )
        expected, frame = availability.design(bindings, spec["run_id"])
    elif phase in ("workload", "boundary"):
        if phase == "workload" and "timing_plan" not in spec["bindings"]:
            check_sources(
                spec["bindings"],
                driver="947cb9ce69c555aceeebc15a6342c42b2905566c4bd609d87bb1bd32814056d1",
            )
        else:
            check_sources(
                spec["bindings"],
                driver="42a92ba07a0033dc5c899cda2fef6a54b842f1df4f731db54761810dafb629b4",
                timing_plan="ac1d1dac6510bbc6bd768af2e8d592a3931fefd06319ef3a92bf6c7770c11286",
            )
        frames = schedule_review.histories(FOLDER, PINS, phase)
        expected = schedule_review.manifest(spec["bindings"], spec["run_id"], frames, phase)
    else:
        check_sources(spec["bindings"], **SOURCES)
        expected = plan(spec["phase"], spec["bindings"], spec["run_id"])
    same(spec, expected, "different timing contract or frame")
    records = []
    reference = None
    for i, slot in enumerate(spec["assignments"]):
        request = fetch(f"{i:02}.start")
        same(request, {"plan": digest(spec), "index": i, **slot}, "unassigned attempt")
        result = fetch(f"{i:02}.result")
        if phase == "outage":
            records.append(availability.verify(request, result, frame))
            continue
        if phase in ("workload", "boundary"):
            record = schedule_review.verify(request, result, frames[slot["origin"]])
            if phase == "boundary":
                if i == 1:
                    reference = result
                elif i == 2:
                    check_prefix(reference, result, 531)
            elif i % 2 == 0:
                reference = result
            else:
                check_prefix(reference, result, record["target"])
            records.append(record)
            continue
        report = audit(request, result)
        target = slot["target"]
        if target is not None:
            require(
                len(result["rows"]) > target
                and [r["tick"] for r in report["retries"]][:1] == [target],
                "missing retry anchor",
            )
            if i % 4 == 0:
                reference = result
            report["match"] = _match(reference, result, target)
        records.append(report)
    cost = fields(fetch("cost"), {"elapsed_ns"})
    total = integer(cost["elapsed_ns"], 1, 10**15)
    charge = sum(
        r["process"]["wall_ns"] if "process" in r else r["cost"]["total_ns"] for r in records
    )
    require(charge <= total, "overlapping trials")
    require(not remaining, "unassigned evidence")
    return {"plan": spec, "elapsed_ns": total, "trials": records, "confirmation": "not_opened"}


def read(path, expected):
    index, payload, actual = _read_bundle(Path(path), schema=SCHEMA)
    same(actual, pin(expected), "wrong external checkpoint")
    require("assessment.json" in payload, "missing assessment")
    saved = payload.pop("assessment.json")
    report = derive(payload)
    same(index["plan_sha256"], digest(report["plan"]), "different enrollment")
    require(canonical_bytes(report) == saved, "assessment differs from recomputation")
    return report


def summarize(report):
    records = report["trials"]
    if report["plan"]["phase"] == "outage":
        (record,) = records
        return {
            "phase": "outage",
            "task": record["task"]["outcome"],
            "ticks": record["task"]["ticks"],
            **record["outage"],
            "profile": record["profile"],
            "confirmation": report["confirmation"],
        }
    if report["plan"]["phase"] in ("workload", "boundary"):
        return {
            "phase": report["plan"]["phase"],
            "trials": len(records),
            "confirmation": report["confirmation"],
            "reintegrated": [
                [
                    r["request"]["origin"],
                    r["request"]["gate"],
                    r["task"]["ticks"],
                    r["task"]["outcome"],
                ]
                for r in records
            ],
        }
    return {
        "phase": report["plan"]["phase"],
        "trials": len(records),
        "tasks": [a["task"]["outcome"] for a in records],
        "jobs": sum(a["timing"]["jobs"] for a in records),
        "all_validations_on_time": all(not a["timing"]["receiver_late"] for a in records),
        "backup_available_when_needed": all(not a["timing"]["needed_backup_late"] for a in records),
        "skipped": sum(len(a["skips"]) for a in records),
        **{
            key: sum(len(a["timing"][key]) for a in records)
            for key in (
                "policy_disagrees",
                "receiver_late",
                "reply_late",
                "backup_late",
                "needed_backup_late",
                "bracket_unknown",
                "bounded_unknown",
            )
        },
        "confirmation": report["confirmation"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--archive", type=Path)
    group.add_argument(
        "--outage", action="store_true", help="review the blocked receiver separately"
    )
    parser.add_argument("--sha256")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    if (args.archive is None) != (args.sha256 is None):
        parser.error("a separate archive requires both --archive and --sha256")
    paths = (
        {args.archive: args.sha256}
        if args.archive
        else {FOLDER / (name + ".nisayon.zip"): v for name, v in PINS.items()}
    )
    if args.outage:
        paths = {
            FOLDER / "outage.nisayon.zip": OUTAGE_PIN,
            FOLDER / "outage-installed.nisayon.zip": OUTAGE_INSTALLED,
        }
    try:
        require(paths, "missing study pins")
        results = [read(path, key) for path, key in paths.items()]
        if not args.archive:
            same(
                [a["plan"]["phase"] for a in results],
                ["outage", "outage"] if args.outage else list(PINS),
                "wrong frame",
            )
        if args.outage:
            source, installed = results
            require(source["plan"]["run_id"] != installed["plan"]["run_id"], "repeated capture")
            first, second = (a["trials"][0] for a in results)
            for key in ("task", "hashes"):
                same(first[key], second[key], "different installed trajectory")
        print(
            json.dumps(
                results if args.full else list(map(summarize, results)), indent=2, allow_nan=False
            )
        )
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        OverflowError,
        EOFError,
        gzip.BadGzipFile,
        zlib.error,
    ) as exc:
        print("Invalid receipt evidence", exc, file=sys.stderr)
        return 1
    except OSError as exc:
        print("Cannot read evidence", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
