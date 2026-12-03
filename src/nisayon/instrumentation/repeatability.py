"""Offline, bounded checks of planned repetitions against a stable reference.

This is a finite-sample metrology check, not an estimate of population variance,
a causal pad effect, or evidence that a supplied uncertainty bound is calibrated.
No independence or probability distribution is inferred from hashes or IDs.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict
from fractions import Fraction

from nisayon.engine.io import decode_json

from .measurement import BoundedObservation, _finite

MAX_PACKET_BYTES = 2 * 1024 * 1024
IDENTITY_FIELDS = {"measurand", "unit", "frame", "method", "calibration_sha256"}


def _fields(value: object, expected: set[str], label: str) -> dict:
    if not isinstance(value, dict) or set(value) != expected:
        raise ValueError(f"{label}: exact fields required")
    return value


def _sha(value: object) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(c not in "0123456789abcdef" for c in value)
    ):
        raise ValueError("lowercase SHA-256 required")


def _observation(value: object, identity: dict) -> BoundedObservation:
    _fields(value, set(BoundedObservation.__dataclass_fields__), "observation")
    observation = BoundedObservation(**value)
    if any(value[key] != identity[key] for key in IDENTITY_FIELDS):
        raise ValueError("observation_identity_mismatch")
    return observation


def _rational(value: Fraction) -> dict:
    return {"numerator": value.numerator, "denominator": value.denominator}


def _bounded_check(lower: Fraction, upper: Fraction, maximum: int | float) -> dict:
    limit = Fraction(maximum)
    return {
        "lower": _rational(lower),
        "upper": _rational(upper),
        "maximum": _rational(limit),
        "status": "within_declared_bounds"
        if upper <= limit
        else "violated"
        if lower > limit
        else "unresolved",
    }


def audit_repeatability(raw: bytes) -> dict:
    """Audit immutable JSON bytes without discarding unsuccessful repetitions.

    Every observation must concern the same stable check standard under the frozen
    configuration. Supplied bounds must enclose its physical value; a reference is
    one shared unknown value, not fresh independent noise for each repetition.
    Cartesian interval propagation makes no probabilistic independence assumption.
    All physical premises require separate qualification.
    """
    if not isinstance(raw, bytes) or len(raw) > MAX_PACKET_BYTES:
        raise ValueError("repeatability packet exceeds 2 MiB or is not immutable bytes")
    report = {
        "schema": "nisayon.instrumentation.repeatability_audit.v1",
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "status": "invalid",
        "errors": [],
        "attempts": [],
        "missing_trials": [],
        "spread": None,
        "maximum_absolute_error": None,
        "physical_decision": "unresolved",
        "scope": "Finite planned observations conditional on supplied bounds and a stable reference; no population coverage, independence, causal effect or deployment qualification",
    }
    try:
        packet = _fields(
            decode_json(raw), {"schema", "contract", "reference", "attempts"}, "packet"
        )
        if packet["schema"] != "nisayon.instrumentation.repeatability_input.v1":
            raise ValueError("unsupported_repeatability_schema")
        contract = _fields(
            packet["contract"],
            {
                "protocol_sha256",
                "configuration_sha256",
                "measurement_identity",
                "reference_identity",
                "planned_trials",
                "maximum_absolute_error",
                "maximum_spread",
            },
            "contract",
        )
        for key in ("protocol_sha256", "configuration_sha256"):
            _sha(contract[key])
        identity = _fields(
            contract["measurement_identity"], IDENTITY_FIELDS, "measurement identity"
        )
        reference_identity = _fields(
            contract["reference_identity"], IDENTITY_FIELDS, "reference identity"
        )
        if any(identity[key] != reference_identity[key] for key in ("measurand", "unit", "frame")):
            raise ValueError("reference_semantics_mismatch")
        # Validate metadata even when every acquisition is absent.
        for metadata in (identity, reference_identity):
            _sha(metadata["calibration_sha256"])
            for key in ("measurand", "unit", "frame", "method"):
                value = metadata[key]
                if not isinstance(value, str) or not value.strip() or len(value) > 256:
                    raise ValueError("nonempty bounded measurement identity required")
        for key in ("maximum_absolute_error", "maximum_spread"):
            if not _finite(contract[key]) or contract[key] < 0:
                raise ValueError(f"{key}: finite nonnegative bound required")
        planned = contract["planned_trials"]
        if (
            not isinstance(planned, list)
            or not 2 <= len(planned) <= 1000
            or any(not isinstance(t, str) or not t.strip() or len(t) > 256 for t in planned)
            or len(set(planned)) != len(planned)
        ):
            raise ValueError("2_to_1000_unique_planned_trials_required")
        reference = _observation(packet["reference"], reference_identity)
        attempts = packet["attempts"]
        if not isinstance(attempts, list) or len(attempts) > len(planned):
            raise ValueError("attempts_must_fit_frozen_plan")
        seen = set()
        observed = []
        for attempt in attempts:
            _fields(attempt, {"trial_id", "configuration_sha256", "observation"}, "attempt")
            trial = attempt["trial_id"]
            if not isinstance(trial, str) or trial not in planned or trial in seen:
                raise ValueError("duplicate_or_unplanned_trial")
            seen.add(trial)
            if attempt["configuration_sha256"] != contract["configuration_sha256"]:
                raise ValueError("configuration_changed_within_repetitions")
            obs = _observation(attempt["observation"], identity)
            report["attempts"].append({"trial_id": trial, "observation": asdict(obs)})
            if obs.status == "observed":
                observed.append((Fraction(obs.lower), Fraction(obs.upper)))
        report["contract"] = contract
        report["reference"] = asdict(reference)
        report["missing_trials"] = [trial for trial in planned if trial not in seen]
        complete = len(observed) == len(planned)
        report["counts"] = {
            "planned": len(planned),
            "recorded": len(attempts),
            "observed": len(observed),
        }
        checks = []
        if len(observed) >= 2:
            lows, highs = zip(*observed, strict=True)
            # The extrema for a spread must belong to distinct repetitions.
            two_lowest = sorted((value, i) for i, value in enumerate(lows))[:2]
            upper = max(
                hi - (two_lowest[0] if two_lowest[0][1] != i else two_lowest[1])[0]
                for i, hi in enumerate(highs)
            )
            lower = max(Fraction(0), max(lows) - min(highs))
            report["spread"] = _bounded_check(lower, upper, contract["maximum_spread"])
            checks.append(report["spread"]["status"])
        if observed and reference.status == "observed":
            lows, highs = zip(*observed, strict=True)
            ref_lo, ref_hi = Fraction(reference.lower), Fraction(reference.upper)
            # Minimum over ONE shared reference and all permitted observations of
            # the largest absolute residual. A shared bias never shrinks with n.
            lower = max(
                Fraction(0),
                (max(lows) - min(highs)) / 2,
                max(lows) - ref_hi,
                ref_lo - min(highs),
            )
            upper = max(max(highs) - ref_lo, ref_hi - min(lows))
            report["maximum_absolute_error"] = _bounded_check(
                lower, upper, contract["maximum_absolute_error"]
            )
            checks.append(report["maximum_absolute_error"]["status"])
        report["status"] = (
            "violated"
            if "violated" in checks
            else "within_declared_bounds"
            if complete and len(checks) == 2 and all(c == "within_declared_bounds" for c in checks)
            else "unresolved"
        )
    except (ValueError, TypeError) as exc:
        report["errors"].append(str(exc))
    return report
