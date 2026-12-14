"""Review the held setting on a separate development panel, with no robot stack."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from nisayon.engine import declarations
from nisayon.engine.assets import POLICY_SHA256
from nisayon.engine.io import decode_json, digest, file_digest
from nisayon.engine.lift_regions import _require, _same, _score, _Study
from nisayon.qualification.bundle import _materialize, _read_bundle, _snapshot

from .run import archive

SCHEMA = "nisayon.lift_threshold.transfer.v1"
FROZEN = "ea98faf4ce94a450278defef1ab9b2e375c61440f79db4ac3cc07ff21e69da71"
PLAN = "18038e1b3ba04ea1252e3f82e0314d4234d2c10f497c77e2714b9c26943c653d"
ROOT = Path(__file__).resolve().parents[3]
RESULT = ROOT / "docs/experiments/results/lift-threshold-2026-12-14"


def _order(folder, data, frozen):
    recovery = declarations.inspect_declaration(folder / "declaration", evidence_root=folder)
    _require(
        recovery["state"] == "terminal_evidence_retained"
        and not recovery["findings"]
        and not recovery["unpublished_files"],
        "incomplete declaration or terminal record",
    )
    declaration = decode_json(data["declaration/declaration.json"])
    arm = declaration["assignment"]
    _require(
        arm["frozen_inputs_sha256"] == FROZEN
        and arm["suite_id"] == frozen["id"]
        and arm["case_id"] == "transfer"
        and arm["arm"] == "four_fixed_senders",
        "wrong assignment",
    )
    _same(declaration["candidate"]["configuration"], frozen["arms"], "changed settings")
    _same(declaration["settings"], {"protocol": PLAN, "order": frozen["order"]}, "changed order")
    _same(
        declaration["source"],
        {"archive": frozen["primary_sha256"], "writer": frozen["writer_sha256"]},
        "wrong candidate origin",
    )
    terminal = decode_json(data["declaration/terminal-result.json"])
    bindings = [
        {"path": name, "sha256": hashlib.sha256(data[name]).hexdigest()}
        for name in sorted(data)
        if name == "identity.json" or name.startswith("transfer/")
    ]
    _same(terminal["terminal_evidence"], bindings, "terminal evidence does not cover every trial")
    prospective = declaration["evidence_scope"] == "prospective_execution"
    expected = {
        "frozen.json",
        "identity.json",
        "declaration/declaration.json",
        "declaration/terminal-start.json",
        "declaration/terminal-result.json",
    }
    for attempt in recovery["attempts"]:
        for key in ("intent_reference", "result_reference"):
            _require(attempt[key] is not None, "incomplete writer attempt")
            expected.add(attempt[key]["path"])
    if prospective:
        expected.update({"reservations.json", "history.json"})
    _require(
        {name for name in data if not name.startswith("transfer/")} == expected,
        "unexpected transfer evidence",
    )
    return prospective


def _check_history(data, frozen, seeds):
    archive = decode_json(data["reservations.json"])
    history = decode_json(data["history.json"])
    _require(
        digest(history) == frozen["previous_history_sha256"]
        and digest(archive) == frozen["reservation_sha256"],
        "history or reservation mismatch",
    )
    _require(not set(history["seeds"]).intersection(seeds), "consumed reset")
    plan = {
        k: v
        for k, v in frozen.items()
        if k not in ("invocation", "reservation_sha256", "frozen_at", "previous_history_sha256")
    }
    for seed, item in zip(seeds, archive["records"], strict=True):
        expected = {
            "schema": "nisayon.development-condition.v1",
            "namespace": "panda-lift:" + POLICY_SHA256,
            "status": "reserved_before_observation",
            "seed": seed,
            "protocol_sha256": digest(plan),
            "invocation_id": frozen["invocation"],
        }
        _same(item["record"], expected, "unbound reservation")


def _paired(results, baseline, seeds):
    paired = list(zip(seeds, results, baseline, strict=True))
    return {
        "met_rule": _score(results, baseline)["eligible"],
        "completed": sum(a["completed"] for a in results),
        "updates": sum(a["updates"] for a in results),
        "calls": sum(a["calls"] for a in results),
        "failed": [s for s, a, _ in paired if not a["completed"]],
        "lost": [s for s, a, b in paired if not a["completed"] and b["completed"]],
        "gained": [s for s, a, b in paired if a["completed"] and not b["completed"]],
        "later_when_both_finish": [
            s for s, a, b in paired if a["completed"] and b["completed"] and a["calls"] > b["calls"]
        ],
        "more_sends": [s for s, a, b in paired if a["updates"] > b["updates"]],
    }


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
        first = _order(root, data, frozen)
    if first:
        _check_history(data, frozen, seeds)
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
    summary = {k: _paired(v, base, seeds) for k, v in metrics.items()}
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
