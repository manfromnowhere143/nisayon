"""Review physical configuration changes in the fixed Ricci G1 simulation domain.

This reader has no simulator, producer, NumPy or candidate import. It trusts
capture and local enrollment completeness relative to an outside checkpoint.
"""

from __future__ import annotations

from pathlib import Path

from nisayon.qualification.bundle import _read_bundle
from nisayon.qualification.models import fields

from .contact_rules import (
    BRAIN,
    FRAMES,
    ROOT,
    RULE,
    assess,
    crossed,
    identity,
    pin,
    recipe,
    require,
    same,
)
from .io import canonical_bytes, decode_json, digest

SCHEMA = "nisayon.g1.contact.v1"
BUNDLE = "nisayon.g1.contact.review.v1"
ADAPTER = "11d6db1892250de13c04b9abd7879e8e46bc54017b9d49a0d6542901d889515d"


def validate_bindings(values):
    fields(values, {"brain", "adapter", "python", "platform", "mujoco", "osqp", "numpy", "scipy"})
    same(
        {k: v for k, v in values.items() if k not in ("platform", "python")},
        {
            "brain": BRAIN,
            "adapter": ADAPTER,
            "mujoco": "3.3.2",
            "osqp": "1.0.4",
            "numpy": "1.26.4",
            "scipy": "1.13.1",
        },
        "unrecognized simulator, adapter or solver",
    )
    require(
        all(type(values[k]) is str and 0 < len(values[k]) < 256 for k in ("platform", "python")),
        "missing runtime",
    )
    require(values["python"].startswith("3.12."), "unsupported python")


def inventory(plan):
    fields(plan, {"schema", "id", "bindings", "rule", "baseline", "development", "terminal"})
    same(plan["schema"], SCHEMA, "unsupported campaign")
    pin(plan["id"])
    validate_bindings(plan["bindings"])
    same(plan["rule"], RULE, "task or evaluator changed")
    same(plan["baseline"], ROOT, "different baseline")
    panels = []
    for key in ("development", "terminal"):
        require(
            isinstance(plan[key], list) and 1 <= len(plan[key]) <= 4,
            "one to four conditions per panel",
        )
        panels.append([identity(x) for x in plan[key]])
    require(
        len(set(panels[0] + panels[1])) == len(panels[0] + panels[1]),
        "condition repeated or exposed",
    )
    return panels


def _check_reservations(plan, reserved):
    dev, terminal = inventory(plan)
    same(
        reserved,
        {
            "schema": "nisayon.qualification.reservations.v1",
            "records": {
                k: {
                    "schema": "nisayon.qualification.condition.v1",
                    "condition_sha256": k,
                    "first_protocol_sha256": digest(plan),
                    "purpose": "investigation" if k in dev else "confirmation",
                }
                for k in dev + terminal
            },
            "scope": "Explicit local store only. Inputs outside this store may already be exposed; no blinding, independence or external freshness is established.",
        },
        "wrong reservation",
    )


def _commission(mode, config):
    """Modeled inspection before entry. A real unit is never inferred from these inputs."""
    require(type(mode) is str and mode in FRAMES, "unknown commissioning case")
    return {
        "observation": None if mode == "interrupted" else config["mu_milli"],
        "carrier": None if mode in ("interrupted", "lost_carrier") else "station",
        "mapping": None
        if mode in ("missing_datum", "interrupted", "lost_carrier")
        else "unregistered_mount"
        if mode == "changed_mapping"
        else "registered_world_z",
        "overhead_ms": FRAMES[mode],
    }


def _commission_gate(observed):
    if any(v is None for v in observed.values()):
        return "unresolved"
    if observed["mapping"] != "registered_world_z":
        return "invalid"
    return "supported"


def decide(stage, results):
    """Use only protected cells for a veto. A failed old controller may need repair."""
    status = _commission_gate(stage["commission"])
    if status != "supported":
        return {"outcome": status, "reason": "commissioning", "gain_m": []}
    role = stage["role"]
    if any(r["status"] == "invalid" for r in results):
        return {"outcome": "invalid", "reason": "acquisition_failed", "gain_m": []}
    if any(r["status"] != "measured" for r in results):
        return {"outcome": "unresolved", "reason": "interrupted", "gain_m": []}
    outcomes = {
        key: [r["metrics"] for r in results if r["cell"] == key]
        for key in ("original", "parent", "joint")
    }
    target = outcomes["parent"] if role == "root" else outcomes["joint"]
    compare = role != "root" and stage["candidate"] != stage["against"]
    pairs = list(zip(target, outcomes["parent"], strict=True))
    gains = (
        [
            new["sustained_m"] - old["sustained_m"]
            for new, old in pairs
            if new["task"] is True and old["task"] is True
        ]
        if compare
        else []
    )
    if any(x["outcome"] == "rejected" for x in target):
        verdict, reason = "rejected", "protected_obligation"
    elif any(
        x["outcome"] != "supported" for x in target + outcomes["parent"] + outcomes["original"]
    ):
        verdict, reason = "unresolved", "incomplete_or_reference"
    elif stage["commission"]["overhead_ms"] + 3000 > 3200:
        verdict, reason = "rejected", "support_exhausted"
    elif compare and any(g < 0.005 for g in gains):
        verdict, reason = "rejected", "insufficient_gain"
    else:
        verdict, reason = "supported", "all_required"
    return {"outcome": verdict, "reason": reason, "gain_m": gains}


class History:
    """A decision receipt is the only promotion. Installation evidence has another lifetime."""

    def __init__(self, root):
        fields(root, {"plan", "reservations"})
        self.plan = root["plan"]
        _check_reservations(self.plan, root["reservations"])
        self.campaign = digest(self.plan)
        self.tip = digest(root)
        self.count = 1
        self.accepted = None
        self.observed = {"status": "no_simulation_observed"}
        self.stages = []
        self.stage = None
        self.enrollment = None
        self.running = None
        self.completed = []
        self.interruptions = []
        self.cache = {}
        self.terminal = None
        self.results = []
        self.pending = []
        self.retries = 0

    def proposal(self, role, candidate, mode):
        require(self.stage is None and self.terminal is None, "unfinished stage or closed campaign")
        require(len(self.stages) < 24, "stage limit")
        require(role in ("root", "screen", "change", "confirm"), "role")
        recipe(candidate)
        if self.accepted is None:
            require(role == "root" and candidate == ROOT, "establish baseline first")
            parent = ROOT
        else:
            require(role != "root", "baseline fixed")
            parent = self.accepted["recipe"]
        if role == "confirm":
            same(candidate, parent, "confirmation must bind current head")
            parent = self.accepted["predecessor"]
        if role in ("change", "screen"):
            require(candidate != parent, "unchanged proposal")
        return {
            "stage": len(self.stages),
            "parent": self.accepted and self.accepted["receipt"],
            "role": role,
            "candidate": candidate,
            "against": parent,
            "mode": mode,
            "commission": _commission(mode, candidate),
        }

    def _begin(self, data, tip):
        same(
            data, self.proposal(data["role"], data["candidate"], data["mode"]), "enrollment changed"
        )
        self.stage = data
        self.enrollment = tip
        self.results = []
        role = data["role"]
        observed = data["commission"]
        if _commission_gate(observed) != "supported":
            previous = set(self.observed.get("possible_mu_milli", []))
            if "mu_milli" in self.observed:
                previous.add(self.observed["mu_milli"])
            if "intended" in self.observed:
                previous.add(self.observed["intended"]["mu_milli"])
            self.observed = {
                "status": "commissioning_incomplete",
                "possible_mu_milli": sorted(
                    previous | {data["against"]["mu_milli"], data["candidate"]["mu_milli"]}
                )
                if observed["observation"] is None
                else [observed["observation"]],
                "mapping": observed["mapping"],
                "other_state": "unknown",
            }
            return
        cells = crossed(data["against"], data["candidate"])
        if role == "root":
            cells = {"parent": ROOT}
        if role == "confirm":
            cells = {"original": ROOT, "parent": data["against"], "joint": data["candidate"]}
        panel = self.plan["terminal" if role == "confirm" else "development"]
        # Reserve room for a complete stage including a failed attempt per slot.
        # A later enrollment must never strand a valid but unexportable prefix.
        require(len(self.completed) + len(panel) * len(cells) <= 128, "campaign acquisition limit")
        require(self.count + 4 * len(panel) * len(cells) + 2 <= 1000, "campaign receipt limit")
        self.pending = [
            {"cell": name, "recipe": value, "condition": condition}
            for condition in panel
            for name, value in cells.items()
        ]

    def next_trial(self):
        require(self.stage is not None and self.pending and self.running is None, "no trial due")
        slot = self.pending[0]
        key = digest([slot["recipe"], slot["condition"]])
        base = {
            **slot,
            "enrollment": self.enrollment,
            "try": self.retries,
            "sequence": len(self.results),
        }
        if self.stage["role"] == "screen" and key in self.cache:
            return "reuse", {**base, "source": self.cache[key]["source"]}
        return "start", {**base, "previous": self.tip}

    def _record(self, metrics, source):
        slot = self.pending.pop(0)
        self.results.append(
            {
                **slot,
                "status": "measured" if metrics else "missing",
                "metrics": metrics,
                "source": source,
            }
        )
        self.retries = 0

    def _finish(self, trace, tip):
        require(self.running is not None, "result without start")
        slot = self.pending[0]
        metrics = assess(trace, self.running)
        self.completed.append(
            {
                "source": tip,
                "assignment": self.running,
                "hashes": trace["hashes"],
                "cost": trace["cost"],
                "metrics": metrics,
            }
        )
        row = trace["rows"][-1]
        self.observed = {
            "status": "last_simulated_sample",
            "source": tip,
            "mu_milli": slot["recipe"]["mu_milli"],
            "recipe": slot["recipe"],
            "condition": slot["condition"],
            "tick": metrics["ticks"],
            "palm_z_m": row[16:18],
            "fixtures": row[5:7],
            "support": row[4],
            "end": trace["end"],
            "service": metrics["outcome"],
        }
        if self.stage["role"] in ("root", "screen") and trace["end"] == "horizon":
            self.cache[digest([slot["recipe"], slot["condition"]])] = {
                "source": tip,
                "metrics": metrics,
            }
        self.running = None
        self._record(metrics, tip)

    def decision(self):
        require(
            self.stage is not None and not self.pending and self.running is None, "stage incomplete"
        )
        verdict = decide(self.stage, self.results)
        return {
            "enrollment": self.enrollment,
            **verdict,
            "promoted": verdict["outcome"] == "supported"
            and self.stage["role"] in ("root", "change"),
            "evidence": digest(self.results),
            "last_observation": digest(self.observed),
        }

    def consume(self, event):
        fields(event, {"previous", "kind", "data"})
        same(event["previous"], self.tip, "broken ancestry")
        kind, data = event["kind"], event["data"]
        tip = digest(event)
        if kind == "enroll":
            self._begin(data, tip)
        elif kind in ("start", "reuse"):
            same([kind, data], list(self.next_trial()), "assignment, attempt or reuse changed")
            if kind == "start":
                self.running = data
                self.observed = {
                    "status": "unknown_after_start",
                    "intended": data["recipe"],
                    "prior": digest(self.observed),
                }
            else:
                entry = self.cache[digest([data["recipe"], data["condition"]])]
                self._record(entry["metrics"], entry["source"])
        elif kind == "result":
            self._finish(data, tip)
        elif kind == "failure":
            require(self.running is not None, "failure without start")
            fields(data, {"start", "reason", "cause"})
            same(data["start"], digest(self.running), "failure attempt mismatch")
            require(
                data["reason"] in ("producer_exception", "invalid_measurement"), "failure reason"
            )
            pin(data["cause"])
            self.running = None
            self._record(None, tip)
            self.results[-1].update(status="invalid", failure=data)
        elif kind == "interrupted":
            require(self.running is not None, "missing start")
            same(data, {"start": digest(self.running)}, "wrong interrupted attempt")
            self.interruptions.append(self.running)
            self.running = None
            self.retries += 1
            if self.retries == 2:
                self._record(None, None)
        elif kind == "decision":
            same(data, self.decision(), "decision inconsistent with evidence")
            entry = {**self.stage, **data, "receipt": tip, "cells": self.results}
            self.stages.append(entry)
            if data["promoted"]:
                self.accepted = {
                    "receipt": tip,
                    "recipe": self.stage["candidate"],
                    "predecessor": self.stage["against"],
                }
            if self.stage["role"] == "confirm":
                self.terminal = data["outcome"]
            self.stage = self.enrollment = None
            self.results = []
        else:
            raise ValueError("unknown receipt")
        self.tip = tip
        self.count += 1

    def report(self):
        return {
            "campaign": self.campaign,
            "checkpoint": self.tip,
            "plan": self.plan,
            "accepted_development": self.accepted,
            "last_observation": self.observed,
            "hardware": "unobserved",
            "confirmation": self.terminal,
            "stages": self.stages,
            "active": self.stage,
            "enrollment": self.enrollment,
            "in_flight": self.running,
            "remaining": self.pending,
            "current_results": self.results,
            "completed": self.completed,
            "interrupted": self.interruptions,
        }


def replay(files):
    require(files and len(files) <= 1000, "invalid receipt count")
    state = None
    for i in range(len(files)):
        name = f"{i:04}.json"
        require(name in files, "missing receipt")
        raw = files[name]
        data = decode_json(raw)
        same_bytes = canonical_bytes(data) + b"\n"
        require(raw == same_bytes, "noncanonical receipt")
        if i == 0:
            state = History(data)
        else:
            state.consume(data)
    return state


def review(path, *, expected_checkpoint, expected_campaign=None):
    """Read a campaign without importing the executable side of the experiment."""
    try:
        index, files, _ = _read_bundle(Path(path), schema=BUNDLE, identity_field="campaign_sha256")
        saved = files.pop("assessment.json")
        ledger = replay({k.removeprefix("evidence/"): v for k, v in files.items()})
        same(index["campaign_sha256"], ledger.campaign, "wrong campaign")
        if expected_campaign is not None:
            same(pin(expected_campaign), ledger.campaign, "unexpected campaign")
        same(pin(expected_checkpoint), ledger.tip, "unexpected checkpoint")
        require(saved == canonical_bytes(ledger.report()) + b"\n", "wrong assessment")
        return ledger.report()
    except (TypeError, KeyError, IndexError, OverflowError, AttributeError) as exc:
        raise ValueError("invalid G1 review input") from exc


def main():
    """Return zero for a verified transport and recomputation, regardless of task verdict."""
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--campaign")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    try:
        result = review(
            args.archive, expected_checkpoint=args.checkpoint, expected_campaign=args.campaign
        )
    except ValueError as exc:
        print(json.dumps({"review": "invalid", "reason": str(exc)}))
        return 1
    except OSError as exc:
        parser.error(str(exc))
    if not args.full:
        short = {
            k: result[k]
            for k in (
                "campaign",
                "checkpoint",
                "accepted_development",
                "confirmation",
                "last_observation",
                "hardware",
                "active",
                "in_flight",
            )
        }
        short["verdicts"] = [s["outcome"] for s in result["stages"]]
        short["returned"] = len(result["completed"])
        short["interrupted"] = len(result["interrupted"])
        result = short
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
