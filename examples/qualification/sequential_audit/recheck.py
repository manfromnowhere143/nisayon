"""Read the pinned case matrix, rederive each observation and check SDK custody."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from contract import read, sha
from fixture import HERE, METHOD, ORDERS, PROTOCOL, assignment, study
from verify import verify

from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.bundle import _read_bundle
from nisayon.qualification.check_bundle import SCHEMA, _inspect_captured

VERDICTS = ("supported", "rejected", "unresolved")


def same(actual, expected, what):
    if canonical_bytes(actual) != canonical_bytes(expected):
        raise ValueError(f"Mismatch in {what}")


def check_bundle(path, row, values, packet, freeze):
    sources = freeze["source_sha256"]
    index, files, pin = _read_bundle(path, schema=SCHEMA, identity_field="model_sha256")
    same(pin, row["bundle_sha256"], "bundle pin")
    inspected = _inspect_captured(index, files, pin)
    same(inspected["review_status"], "verified", "record review")
    result = inspected["assessment"]
    execution = f"{row['arm']}/{row['case']}"
    same(result["execution_path"], execution, "execution path")
    prefix = f"evidence/{execution}/"
    for key, value in values.items():
        same(decode_json(files[prefix + "inputs/" + key]), value, key)
    same(hashlib.sha256(files[prefix + "inputs/code"]).hexdigest(), sources["provider.py"], "code")
    procedure = decode_json(files[prefix + "inputs/procedure"])
    same(digest(procedure["tool"]), freeze["sdk_sha256"], "SDK identity")
    frozen = procedure["sources"]
    same(len(frozen), len(sources), "source count")
    same({Path(name).name: pin for name, pin in frozen.items()}, sources, "procedure")
    runner = next(name for name in frozen if Path(name).name == "run.py")
    same(
        procedure["handlers"],
        {k: {"path": runner, "symbol": k} for k in ("confirm", "review", "score", "observe")},
        "handler bindings",
    )
    model = decode_json(files[prefix + "model.json"])
    for key, kind, deps in (
        ("observe", "observation", ["procedure", "code", "runtime", "population", "reference"]),
        ("score", "analysis", ["procedure", "observe", "population"]),
        (
            "confirm",
            "confirmation",
            ["procedure", "code", "runtime", "sentinel", "scoring", "score"],
        ),
        ("review", "review", ["procedure", "score", "confirm"]),
    ):
        same(
            model["checks"][key],
            {
                "depends_on": deps,
                "kind": kind,
                "refresh": "always" if key == "confirm" else "on_change",
            },
            "check dependencies",
        )
    same(model["decisions"]["inspection"]["depends_on"], ["review"], "review obligation")
    report = decode_json(files[prefix + "execution.json"])
    same(report["status"], "completed", "execution")
    same(
        [a["check"] for a in report["attempts"]],
        ["observe", "score", "confirm", "review"],
        "check order",
    )
    same({a["check"]: a["action"] for a in report["attempts"]}, row["actions"], "actions")
    journal = prefix + "checks/observe/journal/"
    actual = {k[len(journal) :]: decode_json(v) for k, v in files.items() if k.startswith(journal)}
    expected = {}
    if row["actions"]["observe"] == "run":
        for i, label in enumerate(packet["labels"]):
            expected[f"{i:03}/request.json"] = {
                "episode_id": label["episode_id"],
                "plan_sha256": row["plan_sha256"],
            }
            expected[f"{i:03}/label.json"] = label
    same(actual, expected, "requests and observations")
    same(
        result["review"]["artifacts"],
        {
            "observe": packet["labels"],
            "score": packet["assessment"],
            "confirm": row["confirm"],
            "review": row["review"],
        },
        "saved artifacts",
    )


def truth(case, labels, pin):
    """Independent calculation from the frozen assignment. No producer access."""
    _, config, r, speed, control = case
    scale = {"0": 10, "A": 20, "B": 20, "AB": 40}[config]
    for label in labels:
        key = label["episode_id"]
        risk = int(key[-2:]) < r
        distance = scale * (30 + 10 * risk)
        failed = risk and config == "AB"
        if control in ("invalid", "unmeasured"):
            outcome, ref = control, None
        else:
            ref = digest([key, distance, "clean" if control == "strict_sentinel" else control])
            if control == "ambiguous" and not failed:
                outcome = "unclear"
            elif control == "one_wrong" and key == "episode-00":
                outcome = "success"
            else:
                outcome = "failure" if failed else "success"
        same(
            label,
            {"plan_sha256": pin, "episode_id": key, "outcome": outcome, "reference_sha256": ref},
            "authored observation",
        )
    limit = 1200 if control == "strict_sentinel" else 1400
    value = speed * scale if speed is not None else None
    status = "unresolved" if value is None else "rejected" if value > limit else "supported"
    fresh = {
        "condition_sha256": digest({"base_speed": speed, "config": config}),
        "travel_um": value,
        "verdict": status,
    }
    return fresh, r if config == "AB" else 0


def combined(a, b):
    if a == "unresolved" or b == "unresolved":
        return "unresolved"
    return "supported" if a == b == "supported" else "rejected"


def _reservation(root, arm, key):
    same(
        read(root / "conditions" / arm / f"{key}.json"),
        {
            "schema": "nisayon.qualification.condition.v1",
            "purpose": "confirmation",
            "first_protocol_sha256": PROTOCOL,
            "condition_sha256": key,
        },
        "fresh condition reservation",
    )


def check(root, pin):
    protocol = study()
    orders = read(HERE / "orders.json", pin=ORDERS)
    index = read(root / "index.json", pin=sha(pin))
    freeze = read(root / "freeze.json", pin=sha(index["freeze_sha256"]))
    same(freeze["protocol"], PROTOCOL, "protocol")
    same(freeze["draws"], ORDERS, "draws")
    sources = freeze["source_sha256"]
    same(
        sorted(sources),
        ["contract.py", "fixture.py", "provider.py", "recheck.py", "run.py", "verify.py"],
        "implementation files",
    )
    for source_pin in sources.values():
        sha(source_pin)
    implementation = digest(
        [sha(sources[name]) for name in ("provider.py", "contract.py")]
        + [sha(freeze["sdk_sha256"])]
    )
    methods = protocol["methods"]
    pairs = [(c, arm) for c in protocol["cases"] for arm in methods]
    same(len(index["rows"]), len(pairs), "assigned count")
    per_arm = {
        arm: {
            **dict.fromkeys(VERDICTS, 0),
            "false_support": 0,
            "false_reject": 0,
            "label_calls": 0,
            "reused_panels": 0,
            "confirmation_checks": 0,
            "missing_sentinels": 0,
            "missed_mandatory_checks": 0,
            "elapsed_seconds": 0.0,
            "human_seconds": None,
            "charges": None,
            "complete_cost": None,
        }
        for arm in methods
    }
    rows, previous, sequential = [], {}, {}
    reservations = set()
    for row, (case, arm) in zip(index["rows"], pairs, strict=True):
        name = case[0]
        same([row["case"], row["arm"]], [name, arm], "case order")
        packet = read(root / "records" / arm / f"{name}.json")
        same(digest(packet), sha(row["record_sha256"]), "record pin")
        values = assignment(case, METHOD[arm], orders, implementation)
        same(packet["plan"], values["population"], "frozen input")
        result = verify(packet, row["plan_sha256"])
        if result["next_episode_id"] is not None:
            raise ValueError("Study stopped without a terminal status")
        fresh, failures = truth(case, packet["labels"], row["plan_sha256"])
        same(row["confirm"], fresh, "mandatory sentinel")
        if case[3] is not None:
            condition = (arm, case[1], case[3])
            if condition in reservations or case[3] in (30, 40):
                raise ValueError("Reused sentinel condition")
            reservations.add(condition)
            _reservation(root, arm, fresh["condition_sha256"])
        decision = combined(result["verdict"], fresh["verdict"])
        oracle = combined("supported" if failures <= 8 else "rejected", fresh["verdict"])
        same(
            row["review"],
            {
                "verdict": decision,
                "scope": "authored_inspection_only",
                "deployment_decision": "unresolved",
            },
            "scoped review",
        )
        if decision == "supported" and oracle == "unresolved":
            raise ValueError("Unjustified support")
        reuse = arm != "full" and previous.get(arm) == row["plan_sha256"]
        action = "reuse" if reuse else "run"
        same(
            row["actions"],
            {"observe": action, "score": action, "confirm": "run", "review": "run"},
            "reuse",
        )
        previous[arm] = row["plan_sha256"]
        if arm.startswith("sdk_"):
            check_bundle(root / "bundles" / arm / f"{name}.zip", row, values, packet, freeze)
        elif row["bundle_sha256"] is not None:
            raise ValueError("Unexpected SDK archive in native arm")
        if arm == "sdk_sequential":
            sequential[name] = row["record_sha256"]
        if arm == "native_sequential":
            same(row["record_sha256"], sequential[name], "separate sequential calculation")
        calls = 0 if reuse else result["inspected"]
        summary = per_arm[arm]
        summary[decision] += 1
        summary["false_support"] += decision == "supported" and oracle == "rejected"
        summary["false_reject"] += decision == "rejected" and oracle == "supported"
        summary["label_calls"] += calls
        summary["reused_panels"] += reuse
        summary["confirmation_checks"] += row["actions"]["confirm"] == "run"
        summary["missed_mandatory_checks"] += row["actions"]["confirm"] != "run"
        summary["missing_sentinels"] += fresh["travel_um"] is None
        if (
            type(row["wall_seconds"]) not in (int, float)
            or not math.isfinite(row["wall_seconds"])
            or row["wall_seconds"] < 0
        ):
            raise ValueError("Invalid elapsed time")
        summary["elapsed_seconds"] += row["wall_seconds"]
        rows.append(
            {
                "case": name,
                "arm": arm,
                "failures_in_frame": failures,
                "oracle": oracle,
                "audit": result["verdict"],
                "reason": result["reason"],
                "confirm": fresh["verdict"],
                "decision": decision,
                "calls": calls,
                "reused": reuse,
                "witness": result["witness"],
                "record_sha256": row["record_sha256"],
            }
        )
    return {
        "schema": "nisayon.study.accepted-frame-report.v1",
        "index_sha256": pin,
        "scope": "Exposed authored records. No measured owner cost or physical confirmation.",
        "per_arm": per_arm,
        "rows": rows,
        "deployment_decision": "unresolved",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("root", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        report = check(args.root, args.sha256)
        same(read(args.root / "report.json"), report, "saved report")
        print(json.dumps({"verified": len(report["rows"]), "per_arm": report["per_arm"]}))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(2)
