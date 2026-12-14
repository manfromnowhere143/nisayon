"""Local, serialized change qualification for the Ricci G1 contact study.

The executable side owns the producer. Only a receipt derived from a cold
reread can advance development admission. See contact_review for the rule.
"""

from __future__ import annotations

import os
import secrets
import tempfile
from pathlib import Path

from nisayon.qualification.bundle import _pack, _sha
from nisayon.qualification.conditions import reserve_conditions

from .contact_review import BUNDLE, SCHEMA, History, inventory, replay, review
from .contact_rules import ROOT, RULE, assess, require, same
from .declarations import DeclarationConflict, _attempt, _write_once
from .io import canonical_bytes, decode_json, digest
from .succession import _receipts, _store


def _copy(x):
    return decode_json(canonical_bytes(x))


def _check(history, checkpoint):
    if history.tip != checkpoint:
        raise DeclarationConflict("accepted parent or checkpoint changed")


def _append(root, ledger, kind, data):
    receipt = {"kind": kind, "previous": ledger.tip, "data": _copy(data)}
    name = f"{ledger.count:04}.json"
    ledger.consume(receipt)
    _write_once(root / "receipts" / name, receipt)


def create(directory, producer, *, development, terminal):
    """Reserve the two disjoint panels before any acquisition in this campaign."""
    plan = _copy(
        {
            "id": secrets.token_hex(32),
            "schema": SCHEMA,
            "rule": RULE,
            "baseline": ROOT,
            "bindings": producer.bindings(),
            "development": development,
            "terminal": terminal,
        }
    )
    dev, final = inventory(plan)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    root = _store(directory)
    with _attempt(root, "reserve", {"protocol": digest(plan)}):
        reserved = reserve_conditions(root / "conditions", dev, final, digest(plan))
        genesis = {"plan": plan, "reservations": reserved}
        state = History(genesis)
        _write_once(root / "receipts" / "0000.json", genesis)
        return state.report()


def inspect(directory, *, expected_checkpoint=None):
    root = _store(directory)
    with _attempt(root, "inspect", {}):
        ledger = replay(_receipts(root))
        if expected_checkpoint is not None:
            _check(ledger, expected_checkpoint)
        return ledger.report()


def enroll(directory, role, candidate, *, expected_checkpoint, expected_parent, commission="ready"):
    """Enroll a root, development screen, live change or final confirmation."""
    root = _store(directory)
    request = _copy(
        {
            "role": role,
            "candidate": candidate,
            "parent": expected_parent,
            "checkpoint": expected_checkpoint,
            "commission": commission,
        }
    )
    with _attempt(root, "enroll", request):
        ledger = replay(_receipts(root))
        _check(ledger, expected_checkpoint)
        if expected_parent != (ledger.accepted and ledger.accepted["receipt"]):
            raise DeclarationConflict("wrong accepted parent")
        stage = ledger.proposal(role, request["candidate"], commission)
        _append(root, ledger, "enroll", stage)
        return ledger.report()


def resume(directory, producer, *, enrollment, expected_checkpoint, max_trials=None):
    """Continue at the next whole trial. An orphaned start consumes one of two tries."""
    root = _store(directory)
    require(max_trials is None or (type(max_trials) is int and max_trials > 0), "invalid limit")
    with _attempt(root, "acquire", {"enrollment": enrollment, "checkpoint": expected_checkpoint}):
        ledger = replay(_receipts(root))
        _check(ledger, expected_checkpoint)
        require(enrollment and ledger.enrollment == enrollment, "wrong enrollment")
        same(producer.bindings(), ledger.plan["bindings"], "producer changed")
        if ledger.running is not None:
            _append(root, ledger, "interrupted", {"start": digest(ledger.running)})
        acquired = 0
        while ledger.pending:
            kind, data = ledger.next_trial()
            if kind == "reuse":
                _append(root, ledger, kind, data)
                continue
            if acquired == max_trials:
                return ledger.report()
            _append(root, ledger, "start", data)
            # A reported failure is terminal for this slot. Only loss of a worker
            # leaves an orphaned start eligible for one new whole acquisition.
            reason = "producer_exception"
            try:
                result = producer.acquire(_copy(data))
                reason = "invalid_measurement"
                same(producer.bindings(), ledger.plan["bindings"], "producer changed during trial")
                result = _copy(result)
                assess(result, data)
            except Exception as exc:
                failure = {
                    "start": digest(data),
                    "reason": reason,
                    "cause": digest([type(exc).__name__, str(exc)]),
                }
                _append(root, ledger, "failure", failure)
                raise
            _append(root, ledger, "result", result)
            acquired += 1
        cold = replay(_receipts(root))
        _check(cold, ledger.tip)
        _append(root, cold, "decision", cold.decision())
        return cold.report()


def export(directory, output, *, expected_checkpoint):
    """Export a create-only review archive outside the live journal."""
    root, target = _store(directory), Path(output).absolute()
    require(not target.resolve().is_relative_to(root), "export outside the store")
    with _attempt(root, "export", {"checkpoint": expected_checkpoint}):
        files = _receipts(root)
        ledger = replay(files)
        _check(ledger, expected_checkpoint)
        payload = {"evidence/" + k: v for k, v in files.items()}
        payload["assessment.json"] = canonical_bytes(ledger.report()) + b"\n"
        index = {
            "schema": BUNDLE,
            "campaign_sha256": ledger.campaign,
            "files": {k: {"sha256": _sha(v), "bytes": len(v)} for k, v in payload.items()},
        }
        data = _pack({"bundle.json": canonical_bytes(index) + b"\n", **payload})
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            path = Path(tmp) / "review.zip"
            with path.open("xb") as out:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            review(path, expected_checkpoint=ledger.tip, expected_campaign=ledger.campaign)
            os.link(path, target)
    return {
        "campaign": ledger.campaign,
        "checkpoint": ledger.tip,
        "bundle_sha256": _sha(data),
        "bytes": len(data),
    }
