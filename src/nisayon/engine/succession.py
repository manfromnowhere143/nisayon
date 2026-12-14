"""A single local writer for bounded, deterministic slider qualification.

Cooperating writers share one store. Every event commits via the declaration
writer's synced exclusive link. A decision *is* advancement. There is no second
mutable head file to reconcile after a crash.
"""

from __future__ import annotations

import os
import re
import tempfile
import time
import uuid
from copy import deepcopy
from pathlib import Path

from nisayon.qualification.bundle import MAX_FILE_BYTES, MAX_PAYLOAD_BYTES, _pack, _sha
from nisayon.qualification.conditions import reserve_conditions

from . import slider_native
from .declarations import DeclarationConflict, _attempt, _write_once
from .io import canonical_bytes, decode_json, digest
from .succession_review import (
    BUNDLE,
    RULE,
    SCHEMA,
    TERMS,
    Ledger,
    integer,
    inventory,
    replay,
    review_campaign,
    same,
)


def _store(directory):
    root = Path(directory).absolute()
    if root.is_symlink() or not root.is_dir():
        raise ValueError("expected an existing campaign directory")
    return root.resolve(strict=True)


def _receipts(root):
    folder = root / "receipts"
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("missing receipt directory")
    files = {}
    total = 0
    for path in folder.iterdir():
        if path.is_symlink() or not path.is_file():
            raise ValueError("invalid receipt file")
        # An exclusive hard link commits the numbered name, never the pending name.
        if re.fullmatch(r"\.\d{4}\.json\.[0-9a-f]{32}\.pending", path.name):
            continue
        if not re.fullmatch(r"\d{4}\.json", path.name):
            raise ValueError("unexpected receipt")
        total += path.stat().st_size
        if path.stat().st_size > MAX_FILE_BYTES or total > MAX_PAYLOAD_BYTES:
            raise ValueError("receipt exceeds review limit")
        files[path.name] = path.read_bytes()
    return files


class CampaignSession(os.PathLike):
    """Use in place of a campaign path to reuse a verified prefix in this process.

    Keep one handle per local store. Every call still reads the numbered files.
    An independent checkpoint is still needed to reject a valid older history.
    Start a new handle for cold replay. Export always verifies the full history.
    """

    def __init__(self, directory):
        self._directory = Path(directory).absolute()
        self.__verified = None

    def __fspath__(self):
        return os.fspath(self._directory)

    def __str__(self):
        return os.fspath(self)

    def __reduce__(self):
        # Never deserialize a claim to have verified earlier evidence.
        return type(self), (self._directory,)

    def _read(self, root):
        files = _receipts(root)
        saved = self.__verified
        if saved is not None:
            pid, prefix, state = saved
            if (
                pid == os.getpid()
                and len(prefix) <= len(files) <= 4094
                and all(files.get(name) == data for name, data in prefix.items())
            ):
                # Revalidate the root even on a hit. Its dependencies include
                # the current evaluator, decoder, requirements and archive reader.
                replay({"0000.json": files["0000.json"]})
                if len(files) == len(prefix):
                    return deepcopy(state)
                # Keep the pinned v1 reader intact. Only the envelope checks
                # for new events are repeated here. Ledger owns all semantics.
                ledger = deepcopy(state)
                for i in range(len(prefix), len(files)):
                    data = files.get(f"{i:04d}.json")
                    if data is None:
                        raise ValueError("missing or unexpected receipt")
                    event = decode_json(data)
                    if data != canonical_bytes(event) + b"\n":
                        raise ValueError("receipt encoding")
                    ledger.consume(event)
                self.__verified = (pid, files, deepcopy(ledger))
                return ledger

        # A changed prefix may represent another valid history. Apply exactly
        # the ordinary reader and let the caller's pin decide applicability.
        ledger = replay(files)
        self.__verified = (os.getpid(), files, deepcopy(ledger))
        return ledger


def _read(root, directory):
    if type(directory) is CampaignSession:
        return directory._read(root)
    return replay(_receipts(root))


def _open(root, directory):
    ledger = _read(root, directory)
    same(slider_native.bindings(), ledger.plan["bindings"], "runtime or producer changed")
    return ledger


def _append(root, ledger, kind, data):
    event = {"sequence": ledger.number + 1, "previous": ledger.tip, "kind": kind, "data": data}
    ledger.consume(event)
    _write_once(root / "receipts" / f"{ledger.number:04d}.json", event)
    return ledger.tip


def create_campaign(directory, baseline, *, panels, known_mm_s):
    """Freeze all reset blocks before any trial. Include baseline and final panels."""
    plan = decode_json(
        canonical_bytes(
            {
                "schema": SCHEMA,
                "id": uuid.uuid4().hex,
                "baseline": baseline,
                "panels": panels,
                "known_mm_s": known_mm_s,
                "bindings": slider_native.bindings(),
                "rule": RULE,
                "terms": TERMS,
            }
        )
    )
    seen, fresh = inventory(plan)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    root = _store(directory)
    with _attempt(root, "reserve", {"plan": digest(plan)}):
        reservations = reserve_conditions(root / "conditions", seen, fresh, digest(plan))
        genesis = {"plan": plan, "reservations": reservations}
        ledger = Ledger(genesis)
        _write_once(root / "receipts" / "0000.json", genesis)
        return ledger.report()


def inspect_campaign(directory, *, since=None):
    """Read a committed prefix without execution. An optional older pin must be ancestral."""
    ledger = _read(_store(directory), directory)
    if since is not None and since not in ledger.history:
        raise ValueError("expected checkpoint missing from ancestry")
    return ledger.report()


def enroll(directory, candidate, *, expected_checkpoint, expected_parent):
    """Freeze one complete artifact against the caller's head. Exact retries are idempotent."""
    root = _store(directory)
    candidate = decode_json(canonical_bytes(candidate))
    request = {
        "checkpoint": expected_checkpoint,
        "parent": expected_parent,
        "config": digest(candidate),
    }
    with _attempt(root, "enroll", request) as attempt:
        ledger = _open(root, directory)
        if ledger.tip != expected_checkpoint or ledger.head != expected_parent:
            # Historical retries identify the original receipt, never a new stage.
            for stage in [*ledger.stages, ledger.stage]:
                if (
                    stage
                    and stage["parent_receipt"] == expected_parent
                    and (
                        stage["prior"] == expected_checkpoint
                        and canonical_bytes(stage["artifacts"]["candidate"])
                        == canonical_bytes(candidate)
                    )
                ):
                    attempt["status"] = "identical_retry"
                    return stage.get("enrollment", ledger.enrollment)
            raise DeclarationConflict("stale campaign checkpoint or accepted parent")
        return _append(root, ledger, "enroll", ledger.proposal(candidate))


def _run_trial(ledger):
    assignment = ledger.pending
    config = ledger.stage["artifacts"][assignment["role"]]
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    try:
        trace, reset = slider_native.execute(config.copy(), assignment["mm_s"])
        # Even an unencodable return is an observed failure. Only a lost
        # process or unfinished write leaves an unknown start.
        canonical_bytes(trace)
        integer(reset, 0, time.perf_counter_ns() - start)
    except Exception as error:
        status, trace, reset = "invalid", {"failure": type(error).__name__}, None
    else:
        status = "executed"
    cost = {
        "wall_ns": time.perf_counter_ns() - start,
        "cpu_ns": time.process_time_ns() - cpu,
        "reset_ns": reset,
    }
    return {"start": ledger.tip, "status": status, "trace": trace, "cost": cost}


def resume(directory, enrollment, *, max_trials=None, since=None):
    """Continue the frozen stage. A lost start consumes a slot before a whole retry."""
    if max_trials is not None:
        integer(max_trials, 1, 1024)
    root = _store(directory)
    with _attempt(
        root, "resume", {"enrollment": enrollment, "limit": max_trials, "since": since}
    ) as attempt:
        ledger = _open(root, directory)
        if since is not None and since not in ledger.history:
            raise DeclarationConflict("expected checkpoint missing from ancestry")
        if enrollment is None or ledger.enrollment != enrollment:
            if any(s["enrollment"] == enrollment for s in ledger.stages):
                attempt["status"] = "identical_retry"
                return ledger.report()
            raise DeclarationConflict("expected a retained enrollment")
        if ledger.pending:
            _append(
                root,
                ledger,
                "result",
                {"start": ledger.tip, "status": "interrupted", "trace": None, "cost": None},
            )
        completed = 0
        while ledger.outstanding():
            if completed == max_trials:
                return ledger.report()
            _append(root, ledger, "start", ledger.assignment())
            _append(root, ledger, "result", _run_trial(ledger))
            completed += 1
        # Derive promotion from the actual committed evidence, never an in-memory vote.
        verified = _open(root, directory)
        same(verified.tip, ledger.tip, "receipt history changed during execution")
        _append(root, verified, "decision", verified.decision())
        return verified.report()


def export_campaign(directory, output, *, expected_checkpoint):
    """Publish one verified, create-only .nisayon.zip outside the local store."""
    root, target = _store(directory), Path(output).absolute()
    if target.resolve().is_relative_to(root):
        raise ValueError("export outside the store")
    with _attempt(root, "export", {"checkpoint": expected_checkpoint}):
        files = _receipts(root)
        ledger = replay(files)
        same(ledger.tip, expected_checkpoint, "wrong export checkpoint")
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
            review_campaign(
                path, expected_checkpoint=expected_checkpoint, expected_campaign=ledger.campaign
            )
            os.link(path, target)
    return {
        "campaign": ledger.campaign,
        "checkpoint": ledger.tip,
        "bundle_sha256": _sha(data),
        "bytes": len(data),
    }
