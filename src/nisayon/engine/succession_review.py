"""Pure review of the finite slider campaign. No execution or simulator imports."""

from __future__ import annotations

import math
import re
from pathlib import Path

from nisayon.qualification.bundle import _read_bundle
from nisayon.qualification.models import fields

from .io import canonical_bytes, decode_json, digest, file_digest

SCHEMA = "nisayon.slider.campaign.v1"
BUNDLE = "nisayon.slider.review.v1"
XML = "8ef5da6f5a985ec6c7c358bee7fab6e640f2bf9b4c16ce4d02e562c3e46150e5"
ROLES = ("root", "parent", "candidate")
RULE = {
    "target_mm": 100,
    "ticks": 500,
    "dt_ms": 1,
    "settle_ticks": 200,
    "force_limit_n": 6,
    "terminal_error_um": 10000,
    "terminal_speed_um_s": 1000,
    "overshoot_um": 5000,
    "root_peak_increase_um_s": 140000,
    "minimum_gain_um": 250,
    "retained_probe_mm_s": 50,
    "attempts_per_trial": 2,
}
TERMS = {
    "scope": "MuJoCo guided slider, horizontal position and speed in SI, no external assets",
    "policy": "sample x,v every hold_ms, clip kp*(0.1-x)-kd*v to +/-6 N and hold",
    "reset": "new model and data, settle 200 steps, zero clock, x, normal velocity and warm start",
    "coverage": "all three roles in order for each assigned velocity, every post-step sample",
    "goal": "reduce absolute terminal error on every pair against the admitted parent",
    "protection": "all endpoints, rest and overshoot, peak speed increase against original per reset",
    "reference": "trusted simulator signals, Euler and actuator consistency, no physical calibration",
    "evidence": "new executions only, repeated 50 mm/s sentinel and distinct finite stage panels",
    "stopping": "complete assignments, missing is unresolved, producer failure invalid, no early pass",
    "interruption": "charge prior start, one full reset retry of same assignment, never splice",
    "inference": "none, no population or statistical error allowance",
    "promotion": "receipt only, final stage rechecks the accepted change against its predecessor",
}


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def same(a, b, label):
    _require(canonical_bytes(a) == canonical_bytes(b), label)


def integer(value, lo, hi):
    _require(type(value) is int and lo <= value <= hi, "out-of-domain integer")
    return value


def _pin(value):
    _require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "invalid digest")


def policy(config):
    fields(config, {"kp", "kd", "hold_ms"})
    integer(config["kp"], 1, 400)
    integer(config["kd"], 1, 50)
    integer(config["hold_ms"], 1, 100)
    return config


def condition_id(velocity):
    return digest({"model": XML, "initial_mm_s": integer(velocity, -250, 250)})


def inventory(plan):
    """Use actual prescribed resets, independent of panel labels and artifact history."""
    fields(plan, {"schema", "id", "baseline", "known_mm_s", "panels", "bindings", "rule", "terms"})
    _require(
        plan["schema"] == SCHEMA
        and isinstance(plan["id"], str)
        and re.fullmatch("[0-9a-f]{32}", plan["id"]),
        "invalid campaign",
    )
    same(plan["rule"], RULE, "changed root requirement")
    same(plan["terms"], TERMS, "changed assessment")
    policy(plan["baseline"])
    panels, known = plan["panels"], plan["known_mm_s"]
    _require(
        isinstance(known, list) and 1 <= len(known) <= 64 and 50 in known,
        "declare exposed sentinel",
    )
    _require(isinstance(panels, list) and 3 <= len(panels) <= 12, "finite stage count")
    _require(
        all(isinstance(p, list) and 1 <= len(p) <= 4 for p in panels), "empty or excessive panel"
    )
    seen = [condition_id(v) for v in known]
    fresh = [condition_id(v) for p in panels for v in p]
    _require(len(fresh) <= 32 and len(set(seen + fresh)) == len(seen + fresh), "repeated condition")
    return seen, fresh


def _bindings(b):
    fields(b, {"xml", "source", "runtime", "libraries", "reset", "evaluator"})
    same(b["xml"], XML, "plant mismatch")
    _pin(b["evaluator"])
    fields(
        b["source"],
        {
            "orchestrator",
            "adapter",
            "contact",
            "protocol",
            "measurements",
            "models",
            "io",
            "native_measurements",
            "declarations",
            "conditions",
            "bundle",
        },
    )
    for sha in b["source"].values():
        _pin(sha)
    # Inspecting an earlier campaign can cross one audited, directional revision.
    # Continuing it still requires the exact live producer in succession.py.
    source = b["source"]
    recorded = (b["evaluator"], source["io"], source["models"], source["bundle"])
    here = Path(__file__).resolve()
    package = here.parents[1] / "qualification"
    installed = (
        file_digest(here),
        file_digest(here.with_name("io.py")),
        file_digest(package / "models.py"),
        file_digest(package / "bundle.py"),
    )
    if recorded != installed:
        from ._slider_history import ARCHIVED_READER, COMPATIBLE_READER

        _require(
            recorded == ARCHIVED_READER and installed == COMPATIBLE_READER,
            "use the frozen evaluator revision and its exact review dependencies",
        )
    runtime = fields(b["runtime"], {"machine", "system", "python", "packages"})
    same(runtime["packages"], {"mujoco": "3.3.2", "numpy": "1.26.4"}, "unqualified runtime")
    _require(
        all(isinstance(runtime[k], str) and runtime[k] for k in ("machine", "python", "system")),
        "runtime",
    )
    for sha in fields(b["libraries"], {"mujoco", "numpy", "functions"}).values():
        _pin(sha)
    initial = b["reset"]
    _require(
        isinstance(initial, list)
        and len(initial) == 22
        and all(type(x) is float and math.isfinite(x) for x in initial),
        "reset size or values",
    )
    _require(
        -0.00101 < initial[2] < -0.001 and all(x == 0 for i, x in enumerate(initial) if i != 2),
        "unexpected settled reference",
    )


def _root(record):
    fields(record, {"plan", "reservations"})
    plan = record["plan"]
    seen, fresh = inventory(plan)
    _bindings(plan["bindings"])
    key = digest(plan)
    receipts = fields(record["reservations"], {"schema", "records", "scope"})
    _require(
        receipts["schema"] == "nisayon.qualification.reservations.v1"
        and isinstance(receipts["scope"], str),
        "reservation version",
    )
    same(
        receipts["records"],
        {
            v: {
                "schema": "nisayon.qualification.condition.v1",
                "condition_sha256": v,
                "first_protocol_sha256": key,
                "purpose": "investigation" if v in seen else "confirmation",
            }
            for v in seen + fresh
        },
        "reservation inventory",
    )
    return plan


def _metrics(trace, config, velocity, reset):
    """Reconstruct held actions from preceding states. Never trust a task flag."""
    fields(trace, {"initial", "rows", "steps", "warnings", "end_s"})
    initial = reset.copy()
    initial[3] = velocity / 1000
    same(trace["initial"], initial, "wrong observed reset")
    integer(trace["steps"], 500, 500)
    _require(type(trace["warnings"]) is int and trace["warnings"] == 0, "simulator warning")
    _require(type(trace["end_s"]) is float and abs(trace["end_s"] - 0.5) < 1e-12, "termination")
    rows = trace["rows"]
    _require(isinstance(rows, list) and len(rows) == 500, "censored or excess steps")
    x, v = 0.0, velocity / 1000
    peak = overshoot = 0.0
    for i, row in enumerate(rows):
        _require(isinstance(row, list) and len(row) == 6, "row shape")
        if i % config["hold_ms"] == 0:
            intended = max(-6.0, min(6.0, config["kp"] * (0.1 - x) - config["kd"] * v))
        successor, speed, command, applied, acceleration, constraint = row
        missing = successor is None and i == 499
        _require(
            all(
                type(n) is float and math.isfinite(n) and abs(n) < 100
                for n in (row[1:] if missing else row)
            ),
            "invalid primitive",
        )
        _require(command == intended == applied, "issued or applied force mismatch")
        # Horizontal slide with no damping. The velocity equation also binds
        # the *first* step to the reset when both feedback actions saturate.
        _require(abs(v + 0.001 * acceleration - speed) < 1e-12, "inconsistent successor speed")
        _require(
            abs(0.4 * acceleration - applied - constraint) < 1e-7, "inconsistent force balance"
        )
        if missing:
            return None
        _require(abs(x + 0.001 * speed - successor) < 1e-14, "inconsistent successor position")
        x, v = successor, speed
        peak = max(peak, abs(v))
        overshoot = max(overshoot, x - 0.1)
    return {"error_m": abs(x - 0.1), "rest_m_s": abs(v), "overshoot_m": overshoot, "peak_m_s": peak}


def obligations(measures, *, restoration):
    """Relate binary64 observations exactly at integer microunit thresholds."""
    from fractions import Fraction

    failures = []
    for v, group in measures.items():
        root, parent, candidate = group
        for role, m in zip(ROLES, group, strict=True):
            if m is None:
                continue
            for metric, limit in (("error_m", 10000), ("rest_m_s", 1000), ("overshoot_m", 5000)):
                if Fraction(m[metric]) * 1_000_000 > limit:
                    failures.append([v, role, metric])
            if root and (Fraction(m["peak_m_s"]) - Fraction(root["peak_m_s"])) * 1_000_000 > 140000:
                failures.append([v, role, "root_peak"])
        if not restoration and candidate and parent:
            gain = Fraction(parent["error_m"]) - Fraction(candidate["error_m"])
            if gain * 1_000_000 < 250:
                failures.append([v, "candidate", "insufficient_gain"])
    return failures


def _assess(stage, trials, history):
    groups = {}
    seen = {}
    for prior in history:
        for old in prior["trials"]:
            if old["status"] == "complete":
                seen.setdefault((old["mm_s"], old["artifact"]), old["trajectory"])
    mismatches = []
    incomplete = invalid = False
    for trial in trials:
        v = trial["mm_s"]
        groups.setdefault(v, []).append(trial["metrics"])
        incomplete |= trial["metrics"] is None
        invalid |= trial["status"] == "invalid"
        if trial["status"] == "complete":
            key = (v, trial["artifact"])
            value = trial["trajectory"]
            if seen.setdefault(key, value) != value:
                invalid = True
                mismatches.append([v, trial["role"], "inconsistent_restoration"])
    failed = obligations(
        groups,
        restoration=stage["baseline"] == stage["artifacts"]["candidate"]
        and stage["artifacts"]["parent"] == stage["baseline"]
        and stage["kind"] != "proposal",
    )
    if invalid:
        return "invalid", failed + mismatches
    if incomplete or (
        stage["kind"] != "baseline" and any(role != "candidate" for _, role, _ in failed)
    ):
        return "unresolved", failed
    return ("rejected" if failed else "supported"), failed


class Ledger:
    """Fold a committed prefix. The only state transition is a verified decision event."""

    def __init__(self, root):
        self.plan = _root(root)
        self.campaign = self.tip = digest(root)
        self.number = 0
        self.head = None
        self.current = self.previous = self.plan["baseline"]
        self.stages = []
        self.stage = None
        self.enrollment = None
        self.pending = None
        self.attempts = []
        self.trials = []
        self.history = {self.tip}

    def proposal(self, config):
        number = len(self.stages)
        panels = self.plan["panels"]
        _require(not self.stage and number < len(panels), "active stage or campaign closed")
        _require(number == 0 or self.head is not None, "baseline unestablished")
        policy(config)
        if number == 0:
            kind = "baseline"
            same(config, self.current, "first assess the baseline")
        elif number == len(panels) - 1:
            kind = "confirmation"
            same(config, self.current, "confirm the actual accepted deployment")
        else:
            kind = "proposal"
        root = self.plan["baseline"]
        return {
            "index": number,
            "prior": self.tip,
            "kind": kind,
            "campaign": self.campaign,
            "parent_receipt": self.head,
            "baseline": root,
            "artifacts": {
                "root": root,
                "parent": self.previous if kind == "confirmation" else self.current,
                "candidate": config,
            },
            "assigned_mm_s": [50, *panels[number]],
            "reserved_attempts": (1 + len(panels[number])) * len(ROLES) * 2,
        }

    def outstanding(self):
        return len(self.trials) < len(ROLES) * len(self.stage["assigned_mm_s"])

    def assignment(self):
        _require(self.stage and self.outstanding() and self.pending is None, "unexpected trial")
        i = len(self.trials)
        velocity = self.stage["assigned_mm_s"][i // len(ROLES)]
        role = ROLES[i % len(ROLES)]
        config = self.stage["artifacts"][role]
        retry = bool(self.attempts and self.attempts[-1]["slot"] == i)
        return {
            "enrollment": self.enrollment,
            "slot": i,
            "role": role,
            "mm_s": velocity,
            "condition": condition_id(velocity),
            "attempt": 2 if retry else 1,
            "artifact": digest({"config": config, "bindings": self.plan["bindings"]}),
            "block": "regression" if velocity == 50 else "new_panel",
            "execution": "repeat_after_loss" if retry else "new_execution",
        }

    def result(self, record):
        fields(record, {"start", "status", "trace", "cost"})
        _require(self.pending and record["start"] == self.tip, "unbound observation")
        status = record["status"]
        _require(status in ("executed", "interrupted", "invalid"), "unknown attempt")
        cost = record["cost"]
        if status == "interrupted":
            same(cost, None, "interrupted time must remain unknown")
        else:
            fields(cost, {"wall_ns", "cpu_ns", "reset_ns"})
            for key in ("wall_ns", "cpu_ns"):
                integer(cost[key], 0, 2**63 - 1)
            if status == "invalid":
                same(cost["reset_ns"], None, "unknown reset cost")
            else:
                integer(cost["reset_ns"], 0, cost["wall_ns"])
        item = {**self.pending, "start": self.tip, "status": status, "cost": cost}
        m = None
        if status == "executed":
            config = self.stage["artifacts"][item["role"]]
            # A returned bad sample consumed its assignment. Never let a failed
            # semantic check masquerade as a crash and buy a clean retry.
            try:
                m = _metrics(record["trace"], config, item["mm_s"], self.plan["bindings"]["reset"])
            except (ValueError, OverflowError, TypeError) as error:
                item.update(status="invalid", failure=str(error))
            else:
                item["status"] = "complete" if m is not None else "missing"
        elif status == "invalid":
            failure = fields(record["trace"], {"failure"})["failure"]
            _require(isinstance(failure, str) and failure.isidentifier(), "invalid failure")
            item["failure"] = failure
        else:
            same(record["trace"], None, "partial trajectory cannot be admitted")
        self.attempts.append(item)
        if status != "interrupted" or item["attempt"] == 2:
            self.trials.append({**item, "trajectory": digest(record["trace"]), "metrics": m})
        self.pending = None

    def decision(self):
        _require(self.stage and not self.pending and not self.outstanding(), "incomplete stage")
        verdict, failures = _assess(self.stage, self.trials, self.stages)
        advance = verdict == "supported" and self.stage["kind"] != "confirmation"
        return {
            "enrollment": self.enrollment,
            "status": verdict,
            "failures": failures,
            "advance": advance,
            "parent_receipt": self.head,
            "trials_sha256": digest(self.trials),
            "attempts_sha256": digest(self.attempts),
        }

    def consume(self, event):
        fields(event, {"sequence", "previous", "kind", "data"})
        _require(
            integer(event["sequence"], 1, 4095) == self.number + 1
            and event["previous"] == self.tip,
            "missing, reordered or stale receipt",
        )
        kind, data = event["kind"], event["data"]
        pin = digest(event)
        if kind == "enroll":
            _require(
                isinstance(data, dict) and isinstance(data.get("artifacts"), dict), "stage format"
            )
            same(data, self.proposal(data["artifacts"].get("candidate")), "stage changed")
            self.stage, self.enrollment = data, pin
        elif kind == "start":
            same(data, self.assignment(), "assignment or retry changed")
            self.pending = data
        elif kind == "result":
            self.result(data)
        elif kind == "decision":
            same(data, self.decision(), "decision disagrees with primitives")
            if data["advance"]:
                self.previous, self.current = self.current, self.stage["artifacts"]["candidate"]
                self.head = pin
            self.stages.append(
                {
                    **self.stage,
                    **data,
                    "receipt": pin,
                    "head": self.head,
                    "trials": self.trials,
                    "attempts": self.attempts,
                }
            )
            self.stage = self.enrollment = None
            self.attempts, self.trials = [], []
        else:
            raise ValueError("unknown event")
        self.number += 1
        self.tip = pin
        self.history.add(pin)

    def report(self):
        active = None
        if self.stage:
            active = {
                **self.stage,
                "enrollment": self.enrollment,
                "status": "incomplete",
                "pending": self.pending,
                "trials": self.trials,
                "attempts": self.attempts,
            }
        final = self.stages[-1] if len(self.stages) == len(self.plan["panels"]) else None
        return {
            "campaign": self.campaign,
            "checkpoint": self.tip,
            "contract": self.plan,
            "head": self.head,
            "accepted": self.current if self.head else None,
            "stages": self.stages,
            "active": active,
            "confirmation": final["status"] if final else "incomplete",
        }


def replay(files):
    """Interpret canonical receipts only. No saved vote is an input to the evaluator."""
    _require(1 <= len(files) <= 4094, "campaign size")
    for i in range(len(files)):
        name = f"{i:04d}.json"
        _require(name in files, "missing or unexpected receipt")
        raw = files[name]
        value = decode_json(raw)
        _require(raw == canonical_bytes(value) + b"\n", "receipt encoding")
        if i == 0:
            result = Ledger(value)
        else:
            result.consume(value)
    return result


def review_campaign(path, *, expected_checkpoint, expected_campaign=None):
    """Require the exact externally retained tip, including all unsuccessful stages."""
    _pin(expected_checkpoint)
    index, payload, _ = _read_bundle(Path(path), schema=BUNDLE, identity_field="campaign_sha256")
    assessment = payload.pop("assessment.json")
    ledger = replay({k.removeprefix("evidence/"): v for k, v in payload.items()})
    same(index["campaign_sha256"], ledger.campaign, "wrong root in index")
    if expected_campaign is not None:
        same(expected_campaign, ledger.campaign, "wrong external campaign")
    same(expected_checkpoint, ledger.tip, "wrong external checkpoint")
    result = ledger.report()
    _require(assessment == canonical_bytes(result) + b"\n", "saved assessment changed")
    return result
