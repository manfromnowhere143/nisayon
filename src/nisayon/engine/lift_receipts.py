"""Shared checks for retained and prospective Lift comparisons."""

import hashlib

from . import declarations
from .assets import POLICY_SHA256
from .io import decode_json, digest
from .lift_regions import _require, _same, _score


def check_assignment(folder, data, frozen, pin, protocol, label):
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
        arm["frozen_inputs_sha256"] == pin
        and arm["suite_id"] == frozen["id"]
        and arm["case_id"] == "transfer"
        and arm["arm"] == label,
        "wrong assignment",
    )
    _same(declaration["candidate"]["configuration"], frozen["arms"], "changed settings")
    _same(
        declaration["settings"], {"protocol": protocol, "order": frozen["order"]}, "changed order"
    )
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


def check_history(data, frozen, seeds):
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


def paired_results(results, baseline, seeds):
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
