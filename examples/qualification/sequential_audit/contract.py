"""Shared wire format. No stopping logic or label acquisition in this module."""

from __future__ import annotations

import hashlib
from pathlib import Path

from nisayon.engine.io import decode_json, digest
from nisayon.qualification import monitoring_audit_panel
from nisayon.qualification.models import fields

MAX_SIZE = 256
MAX_BYTES = 4 * 1024 * 1024
PLAN = "nisayon.example.accepted-frame-plan.v1"
RECORD = "nisayon.example.accepted-frame-evidence.v1"
METHODS = ("fixed", "curtailed", "sequential")


def read(path: Path, *, pin: str | None = None):
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Example input exceeds 4 MiB")
    if pin is not None and hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("File differs from external digest")
    return decode_json(data)


def count(value, lo: int, hi: int) -> int:
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"Expected an integer in [{lo}, {hi}]")
    return value


def sha(value):
    if not isinstance(value, str) or len(value) != 64 or set(value) - set("0123456789abcdef"):
        raise ValueError("Expected lowercase SHA-256")
    return value


def validate_rule(rule, size, cap):
    fields(rule, {"method", "maximum_failures", "max_errors", "error_basis_sha256"})
    if rule["method"] not in METHODS:
        raise ValueError("Unknown stopping method")
    count(size, 1, MAX_SIZE)
    count(cap, 1, size)
    count(rule["maximum_failures"], 0, size - 1)
    if rule["max_errors"] is None:
        if rule["error_basis_sha256"] is not None:
            raise ValueError("Unknown error bound requires a null witness")
    else:
        count(rule["max_errors"], 0, cap)
        sha(rule["error_basis_sha256"])


def validate(plan, labels, expected_sha256):
    """Validate a complete draw schedule and exactly its supplied ordered prefix."""
    fields(plan, {"schema", "audit", "rule", "implementation_sha256"})
    sha(plan["implementation_sha256"])
    if plan["schema"] != PLAN or digest(plan) != sha(expected_sha256):
        raise ValueError("Wrong plan schema or external identity")
    audit = plan["audit"]
    # The public SDK reconstructs the sorted frame, identities and every draw.
    monitoring_audit_panel(audit)
    if audit["confidence"] != 0.95 or any(r["decision"] != "accepted" for r in audit["frame"]):
        raise ValueError("Require one accepted-only frame and 95% sampling confidence")
    size = len(audit["frame"])
    cap = len(audit["selected"])
    validate_rule(plan["rule"], size, cap)
    if not isinstance(labels, list) or len(labels) > cap:
        raise ValueError("Supply a list no longer than the assigned panel")
    for index, row in enumerate(labels):
        fields(row, {"plan_sha256", "episode_id", "outcome", "reference_sha256"})
        if row["plan_sha256"] != expected_sha256:
            raise ValueError("Label belongs to another plan")
        if row["episode_id"] != audit["selected"][index]["episode_id"]:
            raise ValueError("Expected the next assigned episode in draw order")
        if row["outcome"] not in ("success", "failure", "unclear", "unmeasured", "invalid"):
            raise ValueError("Unsupported reference outcome")
        if row["reference_sha256"] is not None or row["outcome"] not in ("unmeasured", "invalid"):
            sha(row["reference_sha256"])
    return size, cap
