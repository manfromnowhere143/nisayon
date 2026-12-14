"""How much past timing evidence resolved the ambiguous local receipts?"""

import gzip
import io
import json
import sys
import zlib
from dataclasses import asdict

from nisayon.engine.actuator_receipt import Exchange, Receipt, review_receipts
from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import decode_json
from nisayon.qualification.bundle import MAX_FILE_BYTES, _read_bundle

from .plan import DRIFT_PPB, PERIOD, SCHEMA
from .review import FOLDER, PINS, read

INSTALLED = "490e0371a2119e0137d579456c438ae14d8f0c594f57076a97a23dfbe63c814a"


def windows(jobs):
    """Use only the most recent complete exchanges, through the checked reply."""
    job = jobs[-1]
    bounds = []
    for size in range(1, len(jobs) + 1):
        verdict = review_receipts(jobs[-size:], PERIOD, max_drift_ppb=DRIFT_PPB)[-1]
        bounds.append(asdict(verdict))
        if verdict.status != "unresolved":
            break
    # The held-out clock relationship enters only after window selection.
    truth = job.receipt.validated_ns - job.release_ns
    require(all(w["lower_ns"] <= truth <= w["upper_ns"] for w in bounds), "reference excluded")
    return {"tick": job.tick, "within": truth <= PERIOD, "windows": bounds}


def compare(folder=FOLDER):
    results = {}
    source = None
    for name in ("smoke", "natural", "stall", "installed"):
        path = folder / (name + ".nisayon.zip")
        expected = INSTALLED if name == "installed" else PINS[name]
        report = read(path, expected)
        _, payload, sha = _read_bundle(path, schema=SCHEMA)
        same(sha, expected, "archive changed after review")
        if name == "smoke":
            source = report["trials"]
        if name == "installed":
            same(
                [r["hashes"] for r in report["trials"]],
                [r["hashes"] for r in source],
                "installed trajectory changed",
            )
            same(
                [r["task"] for r in report["trials"]],
                [r["task"] for r in source],
                "different installed decision",
            )
        rows = []
        for i, record in enumerate(report["trials"]):
            with gzip.GzipFile(
                fileobj=io.BytesIO(payload[f"evidence/{i:02}.result.json.gz"])
            ) as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
            require(len(data) <= MAX_FILE_BYTES, "oversized trial")
            jobs = []
            for row in decode_json(data)["rows"]:
                hdr, job, ack = row["ingress"], row["job"], row["ack"]
                if job is None:
                    continue
                item = Receipt(ack["epoch"], ack["tick"], ack["command"], ack["validated"])
                jobs.append(
                    Exchange(
                        hdr["epoch"],
                        hdr["tick"],
                        job["key"],
                        hdr["start"],
                        job["sent"],
                        row["reply"],
                        item,
                    )
                )
                if job["sent"] <= hdr["start"] + PERIOD < row["reply"]:
                    rows.append({"trial": i, **windows(jobs)})
            same(
                [r["tick"] for r in rows if r["trial"] == i],
                record["timing"]["bracket_unknown"],
                "different ambiguous set",
            )
        results[name] = {
            "jobs": sum(r["timing"]["jobs"] for r in report["trials"]),
            "unresolved_by_prior_count": [
                sum(
                    r["windows"][min(n, len(r["windows"]) - 1)]["status"] == "unresolved"
                    for r in rows
                )
                for n in range(3)
            ],
            "crossings": rows,
        }
    return results


def main():
    try:
        print(json.dumps(compare(), indent=2, allow_nan=False))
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
