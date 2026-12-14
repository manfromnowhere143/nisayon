"""One bounded planar translation shared by a block of signed error vectors.

All coordinates and radii are integer counts of the declared unit. The
actual error at i is xy_i - translation + local_i. No confidence level,
physical certification, or independence follows from these declarations.
"""

from __future__ import annotations

import hashlib
from fractions import Fraction

from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.models import fields, identifier, label

from ._disks import Disk
from .clocks import integer
from .repeatability import IDENTITY_FIELDS, MAX_PACKET_BYTES, _rational, _sha

LIMIT = 10**15
MAX_TRIALS = 512
UNAVAILABLE = (
    "missing",
    "unmeasured",
    "occluded",
    "sensor_invalid",
    "out_of_distribution",
    "abstained",
)


def _read(raw, contract_sha256, capture_sha256):
    if not isinstance(raw, bytes) or len(raw) > MAX_PACKET_BYTES:
        raise ValueError("expected at most 2 MiB of immutable planar evidence")
    _sha(contract_sha256)
    _sha(capture_sha256)
    if hashlib.sha256(raw).hexdigest() != capture_sha256:
        raise ValueError("capture pin mismatch")
    packet = fields(decode_json(raw), {"schema", "contract", "capture"})
    if packet["schema"] != "nisayon.instrumentation.planar_input.v1":
        raise ValueError("unsupported planar input")
    contract = fields(
        packet["contract"],
        {
            "measurement_identity",
            "configuration_sha256",
            "protocol_sha256",
            "shared_radius",
            "tolerance",
            "planned_trials",
        },
    )
    capture = fields(packet["capture"], {"origin", "contract_sha256", "attempts"})
    if digest(contract) != contract_sha256 or capture["contract_sha256"] != contract_sha256:
        raise ValueError("contract pin mismatch")
    if capture["origin"] not in ("recorded", "exposed_control", "retained_image_analysis"):
        raise ValueError("unknown origin")
    identity = fields(contract["measurement_identity"], IDENTITY_FIELDS)
    for key in ("measurand", "frame", "method", "unit"):
        label(identity[key], key)
    _sha(identity["calibration_sha256"])
    _sha(contract["configuration_sha256"])
    _sha(contract["protocol_sha256"])
    shared = integer(contract["shared_radius"], "shared_radius", 0, LIMIT)
    limit = integer(contract["tolerance"], "tolerance", 0, LIMIT)
    plan = contract["planned_trials"]
    if not isinstance(plan, list) or not 1 <= len(plan) <= MAX_TRIALS:
        raise ValueError("expected 1 to 512 planned readings")
    radii = {}
    for row in plan:
        fields(row, {"trial_id", "local_radius"})
        key = identifier(row["trial_id"])
        if key in radii:
            raise ValueError("duplicate assignment")
        radii[key] = integer(row["local_radius"], "local_radius", 0, LIMIT)
    attempts = capture["attempts"]
    if not isinstance(attempts, list) or len(attempts) > len(plan):
        raise ValueError("attempts outside plan")
    rows, sources = {}, set()
    for row in attempts:
        fields(row, {"trial_id", "status", "xy", "raw_sha256"})
        key = identifier(row["trial_id"])
        if key not in radii or key in rows:
            raise ValueError("duplicate or unplanned reading")
        source = row["raw_sha256"]
        _sha(source)
        if source in sources:
            raise ValueError("repeated source slice")
        sources.add(source)
        xy = row["xy"]
        if row["status"] == "observed":
            if not isinstance(xy, list) or len(xy) != 2:
                raise ValueError("two coordinates required")
            for v in xy:
                integer(v, "coordinate", -LIMIT, LIMIT)
        elif row["status"] not in UNAVAILABLE or xy is not None:
            raise ValueError("unavailable readings require a known status and null coordinates")
        rows[key] = row
    return contract, capture["origin"], shared, limit, radii, rows


def _weights(terms, names):
    if not isinstance(terms, list) or not 1 <= len(terms) <= 3:
        raise ValueError("expected a support of one to three disks")
    weights = {}
    for term in terms:
        fields(term, {"trial_id", "weight"})
        key = term["trial_id"]  # null identifies the disk bounding the reference.
        if key not in names:
            raise ValueError("unknown support member")
        i = names.index(key)
        weight = fields(term["weight"], {"numerator", "denominator"})
        n, d = weight["numerator"], weight["denominator"]
        if i in weights or type(n) is not int or type(d) is not int or not 0 < n <= d <= 10**80:
            raise ValueError("invalid support weight")
        weights[i] = Fraction(n, d)
    if sum(weights.values()) != 1:
        raise ValueError("weights must sum to one")
    return weights


def _certificate(disks, names, terms):
    """Independently check one proposed optimum using a weighted lower bound."""
    if terms is None:
        from ._disks import minimum_power_support

        weights = minimum_power_support(disks)
    else:
        weights = _weights(terms, names)
    x = sum(w * disks[i].x for i, w in weights.items())
    y = sum(w * disks[i].y for i, w in weights.items())
    # The weighted sum of the powers at z is |z - (x,y)|² + lower.
    # Its minimum lower bounds the maximum power at every point.
    lower = (
        sum(
            w * (disks[i].x ** 2 + disks[i].y ** 2 - disks[i].radius ** 2)
            for i, w in weights.items()
        )
        - x * x
        - y * y
    )
    if any((x - d.x) ** 2 + (y - d.y) ** 2 - d.radius**2 > lower for d in disks):
        raise ValueError("certificate does not attain its lower bound")
    return {
        "support": [{"trial_id": names[i], "weight": _rational(w)} for i, w in weights.items()],
        "center": [_rational(x), _rational(y)],
        "minimum_power": _rational(lower),
        "feasible": lower <= 0,
    }


def _evaluate(raw, contract_sha256, capture_sha256, supplied=None):
    contract, origin, shared, limit, radii, rows = _read(raw, contract_sha256, capture_sha256)
    unavailable, disks, names, uncertain = {}, [], [], []
    for key, radius in radii.items():
        row = rows.get(key)
        if row is None or row["status"] != "observed":
            unavailable[key] = "absent" if row is None else row["status"]
            continue
        x, y = row["xy"]
        # The worst error for this trial is |xy| + shared + radius.
        margin = limit - shared - radius
        if margin < 0 or x * x + y * y > margin * margin:
            uncertain.append(key)
        # There is some local error that passes iff the translation is
        # inside this disk. It must be the same translation for every row.
        disks.append(Disk(x, y, limit + radius))
        names.append(key)

    def check(key, bounds, ids):
        if not bounds:
            return None
        terms = None
        if supplied is not None:
            record = supplied.get(key)
            if not isinstance(record, dict) or record.get("support") is None:
                raise ValueError("missing certificate")
            terms = record["support"]
        return _certificate(bounds, ids, terms)

    fixed = check("bounded", [*disks, Disk(0, 0, shared)], [*names, None])
    free = check("unrestricted", disks, names)
    if not fixed["feasible"]:
        status = "violated"
        reason = "no_common_translation" if not free["feasible"] else "outside_reference_bound"
    elif unavailable or uncertain:
        status = "unresolved"
        reason = "incomplete_block" if unavailable else "passes_only_some_realizations"
    else:
        status = "within_declared_bounds"
        reason = "all_realizations_pass"
    return {
        "schema": "nisayon.instrumentation.planar_audit.v1",
        "raw_sha256": capture_sha256,
        "contract_sha256": contract_sha256,
        "measurement_identity": contract["measurement_identity"],
        "origin": origin,
        "planned": len(radii),
        "observed": len(disks),
        "unavailable": unavailable,
        "not_guaranteed": uncertain,
        "bounded": fixed,
        "unrestricted": free,
        "status": status,
        "reason": reason,
        "physical_decision": "unresolved",
        "scope": "All assigned planar residuals under one declared translation and local disks. No physical calibration or deployment decision.",
    }


def audit_planar(raw: bytes, *, contract_sha256: str, capture_sha256: str) -> dict:
    """Check an externally pinned plan and packet. Malformed evidence raises ValueError."""
    return _evaluate(raw, contract_sha256, capture_sha256)


def verify_planar(raw: bytes, report: bytes, *, contract_sha256: str, capture_sha256: str) -> dict:
    """Verify the reported proof against original inputs without solving again."""
    if not isinstance(report, bytes) or len(report) > MAX_PACKET_BYTES:
        raise ValueError("expected at most 2 MiB of immutable report bytes")
    supplied = decode_json(report)
    if not isinstance(supplied, dict):
        raise ValueError("expected planar report")
    checked = _evaluate(raw, contract_sha256, capture_sha256, supplied)
    if canonical_bytes(checked) != canonical_bytes(supplied):
        raise ValueError("report does not follow from the evidence")
    return checked
