"""Review the held setting on a separate development panel, with no robot stack."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from nisayon.engine.io import decode_json, file_digest
from nisayon.engine.lift_receipts import check_assignment, check_history, paired_results
from nisayon.engine.lift_regions import _require, _same, _Study
from nisayon.qualification.bundle import _materialize, _read_bundle, _snapshot

from .run import archive

SCHEMA = "nisayon.lift_threshold.transfer.v1"
FROZEN = "ea98faf4ce94a450278defef1ab9b2e375c61440f79db4ac3cc07ff21e69da71"
PLAN = "18038e1b3ba04ea1252e3f82e0314d4234d2c10f497c77e2714b9c26943c653d"
ROOT = Path(__file__).resolve().parents[3]
RESULT = ROOT / "docs/experiments/results/lift-threshold-2026-12-14"


def assess(files):
    data = {k.removeprefix("evidence/"): v for k, v in files.items()}
    _require(
        "frozen.json" in data and hashlib.sha256(data["frozen.json"]).hexdigest() == FROZEN,
        "unrecognized frozen settings",
    )
    frozen = decode_json(data["frozen.json"])
    seeds = frozen["condition_seeds"]["transfer"]
    _require(
        len(set(seeds)) == len(seeds) == 32 and frozen["protocol_sha256"] == PLAN, "wrong test"
    )
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        _materialize(data, root)
        first = check_assignment(root, data, frozen, FROZEN, PLAN, "four_fixed_senders")
    if first:
        check_history(data, frozen, seeds)
    study = _Study(
        {
            "evidence/" + k: v
            for k, v in data.items()
            if k == "identity.json" or k.startswith("transfer/")
        }
    )
    if first:
        _require(study.context == frozen["original_context"], "different runtime")
    study.phase("transfer")
    order = frozen["order"]
    metrics = {k: [] for k in order}
    for i, seed in enumerate(seeds):
        for j in range(len(order)):
            k = order[(i + j) % len(order)]
            _, _, m = study.episode("transfer", f"{seed}-{k}", seed, k, frozen["arms"][k])
            metrics[k].append(m)
    base = metrics["always"]
    summary = {k: paired_results(v, base, seeds) for k, v in metrics.items()}
    summary["always"]["met_rule"] = None
    return {
        "assigned_seeds": seeds,
        "per_reset": metrics,
        "summary": summary,
        "context": study.context,
        "first_development_panel": first,
        "cost": study.finish(),
        "deployment_decision": "unresolved",
    }


def collect(folder):
    # The declaration lock is an empty local synchronization file, not evidence.
    names = {
        "frozen.json",
        "identity.json",
        "reservations.json",
        "history.json",
        "declaration/declaration.json",
        "declaration/terminal-start.json",
        "declaration/terminal-result.json",
    }
    members = {str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file()}
    _require(
        all(
            n in names
            or n == "declaration/.writer.lock"
            or n.startswith(("declaration/attempts/", "transfer/"))
            for n in members
        ),
        "unexpected local records",
    )
    files = {"evidence/" + k: (folder / k).read_bytes() for k in names & members}
    for name in ("declaration/attempts", "transfer"):
        files.update({f"evidence/{name}/{k}": v for k, v in _snapshot(folder / name).items()})
    return files


def review(path, expected_sha256):
    index, data, sha = _read_bundle(path, schema=SCHEMA, identity_field="protocol_sha256")
    _require(sha == expected_sha256 and index["protocol_sha256"] == PLAN, "transfer pin mismatch")
    saved = decode_json(data.pop("assessment.json"))
    result = assess(data)
    _same(result, saved, "transfer assessment mismatch")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sha256")
    group.add_argument("--export", type=Path)
    args = parser.parse_args()
    pin = args.sha256
    if args.export:
        files = collect(args.export)
        result = assess(files)
        with args.bundle.open("xb") as stream:
            stream.write(archive(files, result, PLAN, SCHEMA))
        pin = file_digest(args.bundle)
    result = review(args.bundle, pin)
    print(json.dumps({"sha256": pin, **result}, indent=2))


if __name__ == "__main__":
    main()
