"""Paired checks on authored examples. Never use this generator for participant cases."""

import argparse
import json
import shutil
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from nisayon import __version__
from nisayon.engine.io import file_digest
from nisayon.qualification import CaseSpec, inspect_change, qualify_change
from nisayon.qualification.example import create_example

# A refusal means that the supplied records cannot be read as a change.
EXPECTED = {
    "ordinary": "adopt",
    "early": "reject",
    "clamp": "reject",
    "disputed": "unresolved",
    "omitted": "unresolved",
    "missing": "refuse",
    "unknown": "refuse",
    "wrong_pin": "refuse",
    "spent": "refuse",
    "stage_only": "refuse",
    "protocol_null": "refuse",
    "reservations_null": "refuse",
    "investigation_null": "refuse",
    "wrong_schema": "refuse",
}


def _control(directory, name):
    receipt = directory / "receipt.json"
    saved = json.loads(receipt.read_bytes())
    if name == "disputed":
        saved["decision"]["software_decision"] = "reject"
    elif name == "omitted":
        saved["bundles"]["confirmation"] = None
    elif name == "missing":
        (directory / "confirmation.nisayon.zip").unlink()
    elif name == "unknown":
        saved["schema"] = "unknown.v42"
    elif name in ("protocol_null", "reservations_null"):
        saved[name.removesuffix("_null")]["sha256"] = None
    elif name in ("spent", "investigation_null", "wrong_schema"):
        path = directory / "reservations.json"
        reservations = json.loads(path.read_bytes())
        for key, row in reservations["records"].items():
            if row["purpose"] == "confirmation":
                if name == "spent":
                    row["first_protocol_sha256"] = "a" * 64
                if name == "wrong_schema":
                    row["schema"] = "unknown.v42"
            elif name == "investigation_null":
                reservations["records"][key] = None
        path.write_text(json.dumps(reservations))
        saved["reservations"]["sha256"] = file_digest(path)
    elif name == "stage_only":
        shutil.copyfile(directory / "investigation.nisayon.zip", receipt)
        return
    elif name == "wrong_pin":
        return
    else:
        raise ValueError("unknown control")
    receipt.write_text(json.dumps(saved))


def produce(root):
    """Use three ordinary executions, then copy only the transport records."""
    root.mkdir()
    project = root / "owner"
    create_example(project, clamp=True)
    for name, function in (
        ("ordinary", "candidate"),
        ("early", "wrong_sign"),
        ("clamp", "clamped"),
    ):
        cases = []
        for leaf in ("case.json", "confirmation.json"):
            record = json.loads((project / leaf).read_bytes())
            record["targets"]["candidate"]["callable"] = function
            cases.append(CaseSpec.from_dict(record))
        qualify_change(
            *cases,
            project=project,
            output=root / f"raw-{name}",
            condition_store=root / f"used-{name}",
        )
    project.rename(root / "owner-offline")
    pins = {}
    for name in EXPECTED:
        origin = {"early": "early", "clamp": "clamp", "stage_only": "clamp"}.get(name, "ordinary")
        directory = root / name
        directory.mkdir()
        for path in (root / f"raw-{origin}").iterdir():
            if path.name.endswith(".nisayon.zip") or path.name in {
                "protocol.json",
                "reservations.json",
                "receipt.json",
            }:
                shutil.copyfile(path, directory / path.name)
        if name != origin:
            _control(directory, name)
        pins[name] = "0" * 64 if name == "wrong_pin" else file_digest(directory / "receipt.json")
    (root / "pins.json").write_text(
        json.dumps({"producer": __version__, "pins": pins}, indent=2) + "\n"
    )


def direct(path, pin):
    if file_digest(path) != pin:
        raise ValueError("External receipt digest mismatch")
    return inspect_change(path.parent)


def observe(fn, path, pin):
    start = perf_counter_ns()
    try:
        result = fn(path, pin)
    except (ValueError, OSError) as exc:
        return "refuse", getattr(exc, "kind", type(exc).__name__), perf_counter_ns() - start
    elapsed = perf_counter_ns() - start
    if result["deployment_decision"] != "unresolved":
        raise ValueError("unexpected deployment claim")
    return result["software_decision"], result["review_status"], elapsed


def compare(root, *, direct_only=False):
    metadata = json.loads((root / "pins.json").read_bytes())
    if set(metadata["pins"]) != set(EXPECTED):
        raise ValueError("Incomplete input set")
    arms = {"direct": direct}
    if not direct_only:
        from nisayon.review import review_change

        arms["receipt"] = lambda path, pin: review_change(path, expected_sha256=pin)
    runs = {}
    for index, (name, expected) in enumerate(EXPECTED.items()):
        times = {arm: [] for arm in arms}
        outcomes = {}
        for repeat in range(4):
            order = list(arms)
            if (index + repeat) % 2:
                order.reverse()
            for arm in order:
                decision, status, elapsed = observe(
                    arms[arm], root / name / "receipt.json", metadata["pins"][name]
                )
                if outcomes.setdefault(arm, (decision, status)) != (decision, status):
                    raise RuntimeError("unstable repeated decision")
                times[arm].append(elapsed)
        runs[name] = {"expected": expected, "observed": outcomes, "elapsed_ns": times}
    summary = {}
    for arm in arms:
        errors = [
            row["observed"][arm][0]
            for row in runs.values()
            if row["observed"][arm][0] != row["expected"]
        ]
        summary[arm] = {
            "correct": len(runs) - len(errors),
            "false_approvals": errors.count("adopt"),
            "lost_adoptions": sum(
                row["expected"] == "adopt" and row["observed"][arm][0] != "adopt"
                for row in runs.values()
            ),
            "missed_refusals": sum(
                row["expected"] == "refuse" and row["observed"][arm][0] != "refuse"
                for row in runs.values()
            ),
            "median_total_ns": median(
                sum(row["elapsed_ns"][arm][r] for row in runs.values()) for r in range(4)
            ),
        }
    return {
        "producer": metadata["producer"],
        "reader": __version__,
        "pins": metadata["pins"],
        "runs": runs,
        "summary": summary,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("produce", "compare", "direct"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.operation == "produce":
        produce(args.directory)
    else:
        report = compare(args.directory, direct_only=args.operation == "direct")
        print(json.dumps(report, indent=2))
        if args.operation == "compare" and any(
            r["correct"] != len(EXPECTED) for r in report["summary"].values()
        ):
            raise SystemExit(1)
