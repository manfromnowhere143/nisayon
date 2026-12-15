"""Read a pinned Nisayon packet without executing a producer or an owner's project."""

from __future__ import annotations

import hashlib
import re
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, TypedDict

from nisayon import __version__
from nisayon.engine.io import canonical_bytes
from nisayon.qualification.bundle import _json, _read_bundle
from nisayon.qualification.checks import CheckerSourceMismatch
from nisayon.qualification.context import tool_identity

from ._catalog import PANELS, ROUTES, TRAIN, Capability, Entry, catalog, discover
from ._snapshot import capture, schema_hint
from ._studies import StudyReport, study

__all__ = [
    "Capability",
    "StudyReport",
    "catalog",
    "study",
    "ChangeReport",
    "Entry",
    "Identity",
    "Report",
    "ReviewError",
    "discover",
    "identify",
    "review",
    "review_change",
]

_DIGEST = re.compile("[0-9a-f]{64}")
_BAD_DATA = (
    ValueError,
    TypeError,
    KeyError,
    IndexError,
    ArithmeticError,
    RecursionError,
    AttributeError,
)


class ReviewError(ValueError):
    """A refusal before a review result. The kind is stable across diagnostic wording."""

    def __init__(self, kind: str, message: str):
        self.kind = kind
        super().__init__(message)


class Identity(TypedDict):
    schema: Literal["nisayon.packet_identity.v1"]
    version: str
    format: str
    sha256: str
    reader: str
    scope: str
    guide: str
    installed: bool
    checkpoint_required: bool
    companions: list[str]
    recorded_checker_matches: bool | None


class Report(TypedDict):
    schema: Literal["nisayon.packet_review.v1"]
    packet: Identity
    status: Literal["reviewed", "assessment_mismatch"]
    differing_fields: list[str]
    software_decision: Literal["adopt", "reject", "unresolved"] | None
    deployment_decision: Literal["unresolved"]
    exit_code: int
    result: dict[str, object]


class ChangeReport(TypedDict):
    schema: Literal["nisayon.change_decision.v1"]
    version: str
    receipt_sha256: str
    protocol_sha256: str
    review_status: Literal["verified", "decision_mismatch"]
    software_decision: Literal["adopt", "reject", "unresolved"]
    deployment_decision: Literal["unresolved"]
    stages: dict[str, str]
    obligations: list[str]
    investigation_action: Literal["run", "reuse"]
    exit_code: int


def _require_pin(expected: str) -> None:
    if not isinstance(expected, str) or not _DIGEST.fullmatch(expected):
        raise ReviewError("pin_required", "Supply the externally retained lowercase SHA-256")


def review_change(receipt: str | Path, *, expected_sha256: str) -> ChangeReport:
    """Decide the whole software change, never infer it from a favourable stage.

    Pin the exact receipt bytes before following any links. Its existing
    transitive references bind the protocol, reservations and stage archives.
    The digest must come from a trusted source separate from the handoff.
    """
    from nisayon.qualification.change import _decode_record, _inspect_receipt, _record_bytes

    _require_pin(expected_sha256)
    path = Path(receipt)
    try:
        root = path.parent.resolve(strict=True)
        raw = _record_bytes(root, path.name)
        if hashlib.sha256(raw).hexdigest() != expected_sha256:
            raise ReviewError("pin_mismatch", "Receipt differs from the supplied SHA-256")
        record = _decode_record(raw)
        if record.get("schema") != "nisayon.qualification.change_receipt.v1":
            raise ReviewError("unsupported_receipt", "Expected a v1 whole-change receipt")
        result = _inspect_receipt(root, record)
    except ReviewError:
        raise
    except OSError as exc:
        raise ReviewError("io_error", str(exc)) from exc
    except _BAD_DATA as exc:
        raise ReviewError("invalid_evidence", str(exc)) from exc
    decision = result["software_decision"]
    return ChangeReport(
        schema="nisayon.change_decision.v1",
        version=__version__,
        receipt_sha256=expected_sha256,
        protocol_sha256=result["protocol_sha256"],
        review_status=result["review_status"],
        software_decision=decision,
        deployment_decision="unresolved",
        stages=result["stages"],
        investigation_action=result["investigation_action"],
        obligations=result["obligations"],
        exit_code={"adopt": 0, "reject": 1, "unresolved": 3}[decision],
    )


def _read(path: Path, expected: str | None, target: Path) -> Identity:
    try:
        raw = capture(path)
    except (ValueError, OSError) as exc:
        raise ReviewError("unreadable_packet", str(exc)) from exc
    actual = hashlib.sha256(raw).hexdigest()
    if expected is not None and actual != expected:
        raise ReviewError("pin_mismatch", "Packet differs from the supplied SHA-256")
    try:
        schema = schema_hint(raw)
        route = ROUTES.get(schema)
        if route is None:
            family, _, version = schema.rpartition(".v")
            if version.isdecimal() and any(name.rpartition(".v")[0] == family for name in ROUTES):
                raise ReviewError("unsupported_version", "No reader for this version of the packet")
            raise ReviewError("unknown_schema", "Unrecognized packet format")
        target.write_bytes(raw)
        del raw
        index, files, verified = _read_bundle(target, schema=schema, identity_field=route.key)
        if verified != actual or not _DIGEST.fullmatch(index[route.key]):
            raise ValueError("Invalid packet identity")
        matches = None
        if route.name == "checks":
            saved = _json(files["assessment.json"])
            matches = isinstance(saved, dict) and canonical_bytes(
                saved.get("checker_tool")
            ) == canonical_bytes(tool_identity())
        if schema == PANELS:
            frozen = _json(files["evidence/frozen.json"])
            if not isinstance(frozen, dict) or frozen.get("id") not in (
                "lift-sender-A",
                "lift-sender-B",
            ):
                raise ValueError("Missing or unknown Lift panel role")
            if frozen["id"] == "lift-sender-A":
                route = TRAIN
    except ReviewError:
        raise
    except _BAD_DATA as exc:
        raise ReviewError("invalid_archive", str(exc)) from exc
    return Identity(
        schema="nisayon.packet_identity.v1",
        version=__version__,
        format=schema,
        sha256=actual,
        reader=route.name,
        recorded_checker_matches=matches,
        scope=route.scope,
        guide=route.guide,
        installed=route.installed,
        checkpoint_required=route.checkpoint,
        companions=[f"{stem}.nisayon.zip" for stem in route.companions],
    )


def identify(path: str | Path, *, expected_sha256: str | None = None) -> Identity:
    """Check envelope and member hashes only. A computed digest supplies no authority."""
    try:
        with TemporaryDirectory(prefix="nisayon-identify-") as tmp:
            return _read(Path(path), expected_sha256, Path(tmp) / "packet")
    except OSError as exc:
        raise ReviewError("io_error", str(exc)) from exc


def _number(text: str) -> Fraction:
    if (
        not isinstance(text, str)
        or len(text) > 100
        or not re.fullmatch(r"[+-]?(?:[0-9]+/[1-9][0-9]*|[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", text)
    ):
        raise ReviewError(
            "invalid_input", "Use a plain decimal or fraction of up to 100 characters"
        )
    return Fraction(text)


def review(
    path: str | Path,
    *,
    expected_sha256: str,
    checkpoint: str | None = None,
    reading: str | None = None,
    error: str | None = None,
) -> Report:
    """Reassess captured bytes using a known reader and an independently retained digest.

    A completed review may report an unsuccessful experiment. Only a native software
    assessment sets software_decision. Study-specific outcomes remain in result.
    """
    _require_pin(expected_sha256)
    source = Path(path)
    try:
        with TemporaryDirectory(prefix="nisayon-packet-") as tmp:
            folder = Path(tmp)
            snapshot = folder / "snapshot"
            packet = _read(source, expected_sha256, snapshot)
            observation = _arguments(packet, checkpoint, reading, error)
            for name in packet["companions"]:
                sibling = source.with_name(name)
                if sibling.is_symlink() or not sibling.is_file():
                    raise ReviewError("missing_companion", f"Require adjacent regular file {name}")
                (folder / name).write_bytes(capture(sibling, companion=True))
            # Only fixed local names reach readers. No archive path or CLI is dispatched.
            stem = {
                "lift-training": "A",
                "lift-confirmation": "B",
                "lift-quota": "quota",
                "lift-conflict": "triple",
            }.get(packet["reader"], "packet")
            target = folder / f"{stem}.nisayon.zip"
            snapshot.rename(target)
            result = _dispatch(packet["reader"], target, expected_sha256, checkpoint, observation)
    except ReviewError:
        raise
    except CheckerSourceMismatch as exc:
        raise ReviewError("checker_source_mismatch", str(exc)) from exc
    except OSError as exc:
        raise ReviewError("io_error", str(exc)) from exc
    except _BAD_DATA as exc:
        raise ReviewError("invalid_evidence", str(exc)) from exc
    decision = result["software_decision"] if packet["reader"] == "qualification" else None
    mismatch = result.get("review_status") == "assessment_mismatch"
    differences = []
    if mismatch:
        saved, current = result["recorded_assessment"], result["assessment"]
        # Native software compares all fields except the reader's own identity.
        excluded = {"assessment_tool"} if packet["reader"] == "qualification" else set()
        differences = sorted(
            k
            for k in (saved.keys() | current.keys()) - excluded
            if k not in saved
            or k not in current
            or canonical_bytes(saved[k]) != canonical_bytes(current[k])
        )
    return Report(
        differing_fields=differences,
        schema="nisayon.packet_review.v1",
        packet=packet,
        status="assessment_mismatch" if mismatch else "reviewed",
        software_decision=decision,
        deployment_decision="unresolved",
        exit_code=3 if mismatch else {None: 0, "adopt": 0, "reject": 1, "unresolved": 3}[decision],
        result=result,
    )


def _arguments(
    packet: Identity, checkpoint: str | None, reading: str | None, error: str | None
) -> tuple[Fraction, Fraction] | None:
    if not packet["installed"]:
        raise ReviewError("source_required", f"Use the source study reader in {packet['guide']}")
    if packet["checkpoint_required"]:
        if not isinstance(checkpoint, str) or not _DIGEST.fullmatch(checkpoint):
            raise ReviewError("checkpoint_required", "Supply the separately retained checkpoint")
    elif checkpoint is not None:
        raise ReviewError("invalid_input", "This format does not use a campaign checkpoint")
    observation = None
    if reading is not None or error is not None:
        if packet["reader"] != "lift-reading" or reading is None or error is None:
            raise ReviewError(
                "invalid_input", "Only direct Lift trials take both reading and error"
            )
        observation = (_number(reading), _number(error))
        if observation[1] < 0:
            raise ReviewError("invalid_input", "Reading uncertainty must be nonnegative")
    return observation


def _dispatch(
    reader: str,
    path: Path,
    pin: str,
    checkpoint: str | None,
    observation: tuple[Fraction, Fraction] | None,
) -> dict:
    match reader:
        case "qualification":
            from nisayon.qualification import inspect_bundle

            return inspect_bundle(path, expected_sha256=pin)
        case "checks":
            from nisayon.qualification import inspect_check_bundle

            return inspect_check_bundle(path)
        case "drive":
            from nisayon.instrumentation import drive

            return drive.review_packet(path, pin)
        case "slider":
            from nisayon.engine import succession_review

            return succession_review.review_campaign(path, expected_checkpoint=checkpoint)
        case "contact":
            from nisayon.engine import contact_review

            return contact_review.review(path, expected_checkpoint=checkpoint)
        case "lift-regions":
            from nisayon.engine import lift_regions

            return lift_regions.review(path, expected_sha256=pin)
        case "lift-reading":
            from nisayon.engine import lift_direct

            panel = lift_direct.direct(path, pin)
            result = panel.boundary() if observation is None else panel.decide(*observation)
            return {"trials": panel.count, **result}
        case "lift-conflict":
            from nisayon.engine import lift_conflict

            return lift_conflict.review(path.parent, expected_sha256=pin)
        case "lift-training" | "lift-confirmation":
            from nisayon.engine import lift_panels

            if reader == "lift-training":
                return lift_panels.training(path.parent, pin)[0]
            return lift_panels.review(path.parent, expected_sha256=pin)
        case "lift-quota":
            from nisayon.engine import lift_budget

            return lift_budget.review(path.parent, expected_sha256=pin)
        case _:
            raise ReviewError("source_required", "No installed semantic reader")
