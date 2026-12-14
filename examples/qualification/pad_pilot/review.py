"""Read a supervised pilot offline. No robot connection and no physical approval."""

import argparse
import json
from pathlib import Path

from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.instrumentation.repeatability import audit_repeatability
from nisayon.qualification.models import fields

HERE = Path(__file__).resolve().parent
IDENTITY = {
    "measurand": "object minus gripper displacement along declared axis",
    "unit": "um",
    "frame": "registered gripper",
}
STATUSES = {
    "missing",
    "unmeasured",
    "occluded",
    "sensor_invalid",
    "out_of_distribution",
    "abstained",
}


def _need(ok, detail):
    if not ok:
        raise ValueError(detail)


def _sha(token):
    _need(
        isinstance(token, str) and len(token) == 64 and all(x in "0123456789abcdef" for x in token),
        "expected SHA-256",
    )


def _whole(value):
    _need(type(value) is int and value >= 0, "an integer nonnegative bound is required")
    return value


def _ids(items):
    _need(
        isinstance(items, list)
        and all(type(k) is str and k.strip() for k in items)
        and len(items) == len(set(items)),
        "unique planned attempts required",
    )
    return items


def _reading(row, error, captures):
    fields(row, {"trial_id", "status", "raw_sha256", "before_um", "after_um"})
    _sha(row["raw_sha256"])
    _need(row["raw_sha256"] not in captures, "capture reused for another reading")
    captures.add(row["raw_sha256"])
    before, after = row["before_um"], row["after_um"]
    if row["status"] in STATUSES:
        _need(before is None and after is None, "unavailable measurement with position")
        return None, None
    _need(
        row["status"] == "observed" and type(before) is int and type(after) is int,
        "observed signed coordinates required",
    )
    d = after - before
    return d - error, d + error


def inspect(plan, observations):
    template = decode_json((HERE / "plan.json").read_bytes())
    fields(plan, set(template))
    fields(observations, {"plan_sha256", "reference", "gauge", "installations"})
    missing = []
    for group in ("apparatus", "limits", "bounds"):
        for key, v in fields(plan[group], set(template[group])).items():
            if v is None:
                missing.append(group + "." + key)
    out = {
        "plan_sha256": digest(plan),
        "status": "unresolved",
        "missing": missing,
        "physical_decision": "unresolved",
        "measurements": [],
        "missing_attempts": [],
    }
    if missing:
        _need(
            not observations["gauge"]
            and not observations["installations"]
            and observations["reference"] is None,
            "observations before a complete measurement declaration",
        )
        return out
    a, b, limits = plan["apparatus"], plan["bounds"], plan["limits"]
    _need(all(type(v) is str and v.strip() for v in a.values()), "apparatus declaration")
    for token in (a["calibration_sha256"], a["reference_calibration_sha256"], b["basis_sha256"]):
        _sha(token)
    _need(a["calibration_sha256"] != a["reference_calibration_sha256"], "shared calibration")
    for v in limits.values():
        _whole(v)
    for k, v in b.items():
        if k != "basis_sha256":
            _whole(v)
    _need(limits["meaningful_change_um"] > 0, "positive task resolution required")
    timing = (b["relative_speed_um_s"] * b["exposure_and_skew_ns"] + 10**9 - 1) // 10**9
    error = 2 * (timing + sum(v for k, v in b.items() if k.endswith("_um")))
    out.update(per_endpoint_timing_um=timing, displacement_bound_um=error, pair_bound_um=2 * error)
    ids = _ids(plan["gauge_trial_ids"])
    if len(ids) < 2:
        missing.append("planned gauge repetitions")
    if not observations["plan_sha256"]:
        missing.append("retained plan identity")
    else:
        _need(out["plan_sha256"] == observations["plan_sha256"], "plan changed")
    if observations["reference"] is None:
        missing.append("stable independent standard")
    if missing:
        _need(
            not observations["gauge"] and not observations["installations"], "unbound observations"
        )
        return out
    standard = fields(observations["reference"], {"lower", "upper", "raw_sha256"})
    _sha(standard["raw_sha256"])
    _need(
        type(standard["lower"]) is int and type(standard["upper"]) is int, "reference micrometres"
    )
    identity = dict(
        IDENTITY, method=a["measurement_method"], calibration_sha256=a["calibration_sha256"]
    )
    ref = dict(
        IDENTITY, method=a["reference_method"], calibration_sha256=a["reference_calibration_sha256"]
    )
    packet = {
        "schema": "nisayon.instrumentation.repeatability_input.v1",
        "contract": {
            "protocol_sha256": digest(plan),
            "configuration_sha256": digest(a),
            "measurement_identity": identity,
            "reference_identity": ref,
            "planned_trials": ids,
            "maximum_absolute_error": limits["gauge_error_um"],
            "maximum_spread": limits["gauge_spread_um"],
        },
        "reference": dict(ref, **standard, status="observed"),
        "attempts": [],
    }
    captures = {standard["raw_sha256"]}
    for row in observations["gauge"]:
        lo, hi = _reading(row, error, captures)
        packet["attempts"].append(
            {
                "trial_id": row["trial_id"],
                "configuration_sha256": digest(a),
                "observation": dict(
                    identity, lower=lo, upper=hi, status=row["status"], raw_sha256=row["raw_sha256"]
                ),
            }
        )
    audit = audit_repeatability(canonical_bytes(packet))
    out["gauge"] = audit
    if [row["trial_id"] for row in observations["gauge"]] != ids:
        missing.append("complete gauge order")
    _need(audit["status"] != "invalid", "invalid gauge evidence")
    if audit["status"] != "within_declared_bounds" or 2 * error >= limits["meaningful_change_um"]:
        missing.append("gauge and discrimination bound")
    order = plan["installation_plan"]
    planned = {}
    blocks = set()
    configurations = {}
    for block in order:
        fields(block, {"installation_id", "condition", "trial_ids", "configuration_sha256"})
        name = block["installation_id"]
        _need(
            type(name) is str
            and name.strip()
            and name not in blocks
            and block["condition"] in ("unchanged", "sham", "changed", "restored"),
            "installation plan",
        )
        _sha(block["configuration_sha256"])
        changed = block["condition"] == "changed"
        _need(
            configurations.setdefault(block["configuration_sha256"], changed) == changed,
            "same configuration for changed and original material",
        )
        blocks.add(name)
        for trial in _ids(block["trial_ids"]):
            _need(trial not in planned and trial not in ids, "trial identity reused")
            planned[trial] = block
    if not order or order[0]["condition"] != "unchanged":
        missing.append("unchanged-pad block first")
    if order and {x["condition"] for x in order} != {"unchanged"}:
        if {x["condition"] for x in order} != {"unchanged", "sham", "changed", "restored"} or order[
            -1
        ]["condition"] != "restored":
            missing.append("matched sham, material and restoration blocks")
    _need(all(x["trial_ids"] for x in order), "no planned attempts in block")
    seen = set()
    unchanged = []
    actual_order = []
    installations = {}
    for attempt in observations["installations"]:
        fields(
            attempt,
            {
                "installation_id",
                "configuration_sha256",
                "record_sha256",
                "wear_and_carryover",
                "setdown",
                "reading",
            },
        )
        obs = attempt["reading"]
        trial = obs["trial_id"]
        _need(trial in planned and trial not in seen, "duplicate or unexpected grasp")
        block = planned[trial]
        _need(
            all(attempt[k] == block[k] for k in ("installation_id", "configuration_sha256")),
            "installation mismatch",
        )
        record = attempt["record_sha256"]
        _sha(record)
        _need(
            installations.setdefault(record, block["installation_id"]) == block["installation_id"],
            "installation record reused across mounts",
        )
        _need(
            attempt["wear_and_carryover"]
            and attempt["setdown"] in ("observed", "failed", "unknown"),
            "missing history",
        )
        lo, hi = _reading(obs, error, captures)
        seen.add(trial)
        actual_order.append(trial)
        out["measurements"].append(
            {
                "trial": trial,
                "condition": block["condition"],
                "lower": lo,
                "upper": hi,
                "status": obs["status"],
                "setdown": attempt["setdown"],
            }
        )
        if lo is None or attempt["setdown"] != "observed":
            missing.append("observation or support for " + trial)
        elif block["condition"] == "unchanged":
            unchanged.append((lo, hi))
    out["missing_attempts"] = [key for key in planned if key not in seen]
    if actual_order != list(planned):
        missing.append("complete planned order")
    if len(unchanged) < 2:
        missing.append("ordinary unchanged-pad variability")
    else:
        upper = max(
            hi - lo
            for i, (_, hi) in enumerate(unchanged)
            for j, (lo, _) in enumerate(unchanged)
            if i != j
        )
        out["unchanged_spread_upper_um"] = upper
        if upper > limits["unchanged_spread_um"]:
            missing.append("unchanged-pad spread above budget")
    if not missing:
        out["status"] = "records_complete"
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=HERE)
    folder = parser.parse_args().directory
    try:
        report = inspect(
            *(
                decode_json((folder / name).read_bytes())
                for name in ("plan.json", "observations.json")
            )
        )
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        report = {"status": "invalid", "reason": str(exc), "physical_decision": "unresolved"}
    except OSError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "records_complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
