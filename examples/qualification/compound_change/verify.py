"""Read-only semantic review of the frozen, authored compound-change packet.

No producer, handler or native selector is imported. The SDK reconstructs its
records; the arithmetic, assignment and final decisions are checked here. Valid
records do not authenticate execution or establish a physical measurement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import stat
from collections import Counter
from fractions import Fraction
from pathlib import Path, PurePosixPath

from nisayon.engine.io import canonical_bytes, decode_json
from nisayon.qualification.bundle import _read_bundle
from nisayon.qualification.check_bundle import SCHEMA, _inspect_captured

PROTOCOL_SHA256 = "9769d19f6bb7534ca57d9c1d0f41e110c0484a345cf5fc6ac91b48d0d684b953"
PROTOCOL_COMMIT = "efa89ed68b425f4a5cc48e7bed2e11ef49df7120"
CHECKS = ("reference", "observe", "score", "fresh_observe", "fresh_score", "confirm", "review")
CONFIGS = ("original", "A", "B", "AB")
ARMS = ("sdk", "dependency_baseline", "full_rerun")
SCIENCE_INPUTS = {
    "configuration",
    "history",
    "diagnostic",
    "confirmation",
    "scoring",
    "reference_data",
    "population",
    "runtime",
    "measurement",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(value):
    return sha(canonical_bytes(value))


def same(actual, expected, label):
    require(canonical_bytes(actual) == canonical_bytes(expected), f"{label}: value mismatch")


def mapping(value, required, label, optional=()):
    require(isinstance(value, dict), f"{label}: expected object")
    require(set(required) <= set(value) <= set(required) | set(optional), f"{label}: fields")
    return value


def digest_string(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), "invalid SHA-256")
    return value


def safe_path(root, name):
    require(isinstance(name, str) and name, "empty relative path")
    relative = PurePosixPath(name)
    require(
        not relative.is_absolute()
        and relative.as_posix() == name
        and all(part not in (".", "..") for part in relative.parts),
        "unsafe relative path",
    )
    path = root
    for part in relative.parts:
        path = path / part
        require(not path.is_symlink(), "symlink in packet path")
    require(path.resolve().is_relative_to(root), "packet path escapes root")
    return path


def read(root, name, limit=2 * 1024 * 1024):
    path = safe_path(root, name)
    require(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_NONBLOCK"), "unsupported read platform")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "packet member is not regular")
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, "packet member exceeds bound")
    return raw


def seconds(value, label):
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0, f"{label}: time")
    return value


def condition(case, config, phase, protocol):
    return {
        "case": case["id"],
        "configuration": config,
        "phase": phase,
        "initial_position_um": protocol["measurement"][f"{phase}_start_um"],
    }


def expected_inputs(case, config, protocol, runtime):
    unknown = case["history"] == "unknown" and config == "AB"
    sequences = {
        "original": ["original"],
        "A": ["original", "A"],
        "B": ["original", "B"],
        "AB": ["original", "A", "AB"],
    }
    return {
        "configuration": {
            "speed_mm_s": case["speed"] if config in ("A", "AB") else 40,
            "exposure_ms": case["exposure"] if config in ("B", "AB") else 10,
        },
        "history": None
        if unknown
        else {
            "sequence": sequences[config],
            "reset": "authored stateless endpoint calculation",
            "physical_state_measured": False,
        },
        "diagnostic": condition(case, config, "diagnostic", protocol),
        "confirmation": condition(case, config, "confirmation", protocol),
        "scoring": protocol["reference"],
        "reference_data": protocol["reference"],
        "population": {
            "scope": "six authored development cases",
            "physical_population_qualified": False,
        },
        "runtime": runtime,
        "measurement": {
            "contract": protocol["measurement"],
            "error_um": case["error_um"],
            "combined_status": case["combined_status"],
        },
    }


def observation(case, config, phase, protocol, inputs):
    probe = condition(case, config, phase, protocol)
    configuration = inputs["configuration"]
    travel = configuration["speed_mm_s"] * configuration["exposure_ms"]
    missing = config == "AB" and case["combined_status"] == "missing"
    raw = (
        None
        if missing
        else {
            "start_um": probe["initial_position_um"],
            "end_um": probe["initial_position_um"] + travel,
            "travel_um": travel,
            "origin": "analytic_fixture",
        }
    )
    return {
        "condition": probe,
        "configuration": configuration,
        "raw": raw,
        "bounded": {
            "measurand": "exposure_travel",
            "unit": "um",
            "frame": "conveyor_axis",
            "lower": None if missing else travel - case["error_um"],
            "upper": None if missing else travel + case["error_um"],
            "method": "authored_integer_endpoints",
            "calibration_sha256": identity(protocol["measurement"]),
            "raw_sha256": identity(raw),
            "status": "missing" if missing else "observed",
        },
    }


def score(observed, maximum):
    bound = observed["bounded"]
    if bound["status"] != "observed":
        verdict = "unresolved"
    elif Fraction(bound["upper"]) <= Fraction(maximum):
        verdict = "supported"
    elif Fraction(bound["lower"]) > Fraction(maximum):
        verdict = "rejected"
    else:
        verdict = "unresolved"
    return {"verdict": verdict, "limit_um": maximum}


def expected_artifacts(case, config, protocol, inputs):
    if inputs["history"] is None:
        return {}, "unresolved"
    observed = observation(case, config, "diagnostic", protocol, inputs)
    fresh = observation(case, config, "confirmation", protocol, inputs)
    first_score = score(observed, protocol["reference"]["limit_um"])
    fresh_score = score(fresh, protocol["reference"]["limit_um"])
    verdicts = (first_score["verdict"], fresh_score["verdict"])
    decision = (
        "unresolved"
        if "unresolved" in verdicts
        else "reject"
        if "rejected" in verdicts
        else "adopt"
    )
    return {
        "reference": {"reference": protocol["reference"], "origin": "frozen authored reference"},
        "observe": observed,
        "score": first_score,
        "fresh_observe": fresh,
        "fresh_score": fresh_score,
        "confirm": {
            "verdict": fresh_score["verdict"],
            "condition_sha256": identity(inputs["confirmation"]),
            "fresh_execution": True,
            "physical_confirmation": False,
        },
        "review": {"software_decision": decision, "deployment_decision": "unresolved"},
    }, decision


def expected_actions(config, arm, unknown):
    if unknown:
        return {}
    return {
        name: "reuse"
        if name == "reference" and config != "original" and arm != "full_rerun"
        else "run"
        for name in CHECKS
    }


def check_sdk(root, row, sources):
    path = safe_path(root, row["bundle"])
    expected_sha = digest_string(row["bundle_sha256"])
    # Capture once, then reconstruct and inspect these same bytes. No extraction
    # into the study, owner-source reads or producer execution occurs here.
    index, files, actual_sha = _read_bundle(path, schema=SCHEMA, identity_field="model_sha256")
    require(actual_sha == expected_sha, "SDK bundle digest mismatch")
    result = _inspect_captured(index, files, actual_sha)
    require(result["review_status"] == "verified", "SDK record review failed")
    assessment = result["assessment"]
    reviewed = assessment["review"]
    prefix = "evidence/" + assessment["execution_path"] + "/"
    execution = decode_json(files[prefix + "execution.json"])
    declaration = decode_json(files[prefix + "model.json"])
    require(set(declaration["checks"]) == set(CHECKS), "SDK check assignment differs")
    common = {"procedure", "code", "runtime"}
    acquisition = common | {"configuration", "measurement", "history"}
    expected_graph = {
        "reference": ("observation", common | {"reference_data"}, "on_change"),
        "observe": ("observation", acquisition | {"diagnostic"}, "on_change"),
        "score": ("analysis", {"procedure", "observe", "scoring"}, "on_change"),
        "fresh_observe": ("observation", acquisition | {"confirmation", "population"}, "always"),
        "fresh_score": ("analysis", {"procedure", "fresh_observe", "scoring"}, "on_change"),
        "confirm": (
            "confirmation",
            {"procedure", "fresh_score", "diagnostic", "confirmation", "population"},
            "always",
        ),
        "review": ("review", {"procedure", "reference", "score", "confirm"}, "on_change"),
    }
    for key, (kind, dependencies, refresh) in expected_graph.items():
        declared = declaration["checks"][key]
        require(
            declared["kind"] == kind
            and set(declared["depends_on"]) == dependencies
            and declared["refresh"] == refresh,
            f"SDK dependency contract: {key}",
        )
    require(set(declaration["decisions"]) == {"finite_relation"}, "SDK decision assignment")
    same(
        declaration["decisions"]["finite_relation"]["depends_on"],
        ["review"],
        "SDK acceptance dependencies",
    )
    procedure = decode_json(files[prefix + "inputs/procedure"])
    mapping(procedure, {"tool", "sources", "handlers"}, "SDK implementation identity")
    recorded_sources = {Path(name).name: value for name, value in procedure["sources"].items()}
    require(len(recorded_sources) == len(procedure["sources"]) == 3, "ambiguous SDK source binding")
    same(
        recorded_sources,
        {
            name: sources["sources/" + name]
            for name in ("run.py", "handlers.py", "native_selector.py")
        },
        "SDK implementation source snapshot",
    )
    require(
        sha(files[prefix + "inputs/code"]) == sources["sources/handlers.py"],
        "SDK code snapshot mismatch",
    )
    require(
        SCIENCE_INPUTS <= set(declaration["inputs"]) <= SCIENCE_INPUTS | {"code", "procedure"},
        "SDK scientific input assignment differs",
    )
    same(execution["status"], row["execution_status"], "SDK execution status")
    same(reviewed["artifacts"], row["artifacts"], "SDK artifacts")
    same(
        {attempt["check"]: attempt["action"] for attempt in execution["attempts"]},
        row["actions"],
        "SDK actions",
    )
    require(all(x["status"] == "completed" for x in execution["attempts"]), "SDK failed attempt")
    require(execution["deployment_decision"] == "unresolved", "SDK deployment claim")
    for key in SCIENCE_INPUTS:
        expected = row["inputs"][key]
        if expected is None:
            require(execution["state"]["inputs"][key] is None, f"SDK unknown input: {key}")
            require(prefix + "inputs/" + key not in files, f"SDK unknown input acquired: {key}")
        else:
            same(decode_json(files[prefix + "inputs/" + key]), expected, f"SDK input: {key}")
    for name in ("fresh_observe", "confirm"):
        require(declaration["checks"][name]["refresh"] == "always", "fresh check is cacheable")
    same(row["sdk_state"], execution["state"], "SDK state")
    previous = decode_json(files[prefix + "previous.json"])
    return {"previous": previous, "state": execution["state"]}


def row_costs(row, expected, overall):
    value = mapping(
        row["costs"],
        {
            "selection_seconds",
            "execution_seconds",
            "portable_export_seconds",
            "row_wall_seconds",
            "analytic_observation_calls",
            "observed_intervals",
            "physical_measurements",
            "complete_cost",
        },
        "row costs",
    )
    for key in ("execution_seconds", "portable_export_seconds", "row_wall_seconds"):
        seconds(value[key], key)
    if value["selection_seconds"] is not None:
        seconds(value["selection_seconds"], "selection_seconds")
    require(value["row_wall_seconds"] <= overall + 1e-9, "row clock exceeds study wall time")
    for key in ("analytic_observation_calls", "observed_intervals", "physical_measurements"):
        require(type(value[key]) is int and value[key] >= 0, f"{key}: count")
    calls = 0 if not expected else 2
    intervals = (
        sum(
            expected[key]["bounded"]["status"] == "observed" for key in ("observe", "fresh_observe")
        )
        if expected
        else 0
    )
    require(value["analytic_observation_calls"] == calls, "observation call count")
    require(value["observed_intervals"] == intervals, "observed interval count")
    require(value["physical_measurements"] == 0, "authored fixture claims physical measurements")
    require(value["complete_cost"] is None, "unknown complete cost promoted to measured")
    return calls


def verify(root: Path, expected_sha256: str) -> dict:
    root = Path(root).resolve(strict=True)
    raw_index = read(root, "index.json")
    require(sha(raw_index) == digest_string(expected_sha256), "study index digest mismatch")
    index = mapping(
        decode_json(raw_index),
        {
            "schema",
            "protocol_sha256",
            "protocol_commit",
            "sources",
            "rows",
            "costs",
            "wall_seconds",
        },
        "index",
    )
    require(index["schema"] == "nisayon.compound_change.study.v1", "unsupported study schema")
    require(index["protocol_sha256"] == PROTOCOL_SHA256, "not the frozen protocol")
    require(index["protocol_commit"] == PROTOCOL_COMMIT, "not the frozen protocol commit")
    protocol_raw = read(root, "protocol.json")
    require(sha(protocol_raw) == PROTOCOL_SHA256, "protocol bytes changed")
    protocol = decode_json(protocol_raw)
    same(protocol["configs"], list(CONFIGS), "configurations")
    same(protocol["execution"]["arms"], list(ARMS), "arms")
    same(protocol["execution"]["common_checks"], list(CHECKS), "checks")
    require(
        isinstance(index["sources"], dict) and 1 <= len(index["sources"]) <= 32, "source inventory"
    )
    for name, expected_sha in index["sources"].items():
        require(name.startswith("sources/"), "source snapshot must be under sources/")
        require(
            sha(read(root, name)) == digest_string(expected_sha), "source snapshot digest mismatch"
        )
    required_sources = {"run.py", "handlers.py", "verify.py", "native_selector.py"}
    require(
        required_sources <= {PurePosixPath(x).name for x in index["sources"]},
        "missing source snapshot",
    )
    wall = seconds(index["wall_seconds"], "study wall_seconds")
    require(wall <= protocol["budget"]["wall_seconds"], "study wall budget exceeded")
    common = mapping(
        index["costs"],
        {
            "intake_setup_seconds",
            "dependency_declaration_check_seconds",
            "active_human_seconds",
            "physical_setup_reset_measurement_seconds",
            "maintenance_seconds",
            "complete_cost",
        },
        "common costs",
    )
    for key in ("intake_setup_seconds", "dependency_declaration_check_seconds"):
        require(seconds(common[key], key) <= wall + 1e-9, "common phase exceeds wall time")
    require(
        all(
            common[k] is None
            for k in set(common) - {"intake_setup_seconds", "dependency_declaration_check_seconds"}
        ),
        "unmeasured cost promoted to measured",
    )
    same(
        decode_json(read(root, "source-freeze.json")),
        {
            "protocol_sha256": PROTOCOL_SHA256,
            "protocol_commit": PROTOCOL_COMMIT,
            "sources": index["sources"],
            "outcomes_generated": False,
        },
        "retained source freeze",
    )
    cases = {case["id"]: case for case in protocol["cases"]}
    assigned = {(case, config, arm) for case in cases for config in CONFIGS for arm in ARMS}
    require(
        isinstance(index["rows"], list) and len(index["rows"]) == len(assigned),
        "incomplete assignment",
    )
    seen, paths, bundles = set(), set(), set()
    outcomes, action_table, calls, sdk_records = {}, {}, Counter(), {}
    recorded_runtime = None
    for entry in index["rows"]:
        mapping(entry, {"path", "sha256", "case", "config", "arm"}, "row index")
        key = (entry["case"], entry["config"], entry["arm"])
        require(key in assigned and key not in seen, "duplicate or unknown assignment")
        require(entry["path"] not in paths, "duplicate row path")
        seen.add(key)
        paths.add(entry["path"])
        raw = read(root, entry["path"], 256 * 1024)
        require(sha(raw) == digest_string(entry["sha256"]), "row digest mismatch")
        row = mapping(
            decode_json(raw),
            {
                "case",
                "config",
                "arm",
                "inputs",
                "artifacts",
                "actions",
                "execution_status",
                "software_decision",
                "deployment_decision",
                "bundle",
                "bundle_sha256",
                "costs",
                "sdk_state",
                "selection_inputs",
                "artifact_receipts",
            },
            "row",
            optional={"schema"},
        )
        same((row["case"], row["config"], row["arm"]), key, "row identity")
        mapping(row["inputs"], SCIENCE_INPUTS, "scientific inputs", optional={"code"})
        runtime = mapping(
            row["inputs"]["runtime"], {"python", "implementation", "scope"}, "runtime"
        )
        require(
            isinstance(runtime["python"], str)
            and re.fullmatch(r"3\.12\.\d+", runtime["python"])
            and runtime["implementation"] == "cpython"
            and runtime["scope"] == "offline analytic fixture",
            "unqualified runtime declaration",
        )
        if recorded_runtime is None:
            recorded_runtime = runtime
        same(runtime, recorded_runtime, "runtime changed within comparison")
        case, config, arm = cases[key[0]], key[1], key[2]
        expected = expected_inputs(case, config, protocol, runtime)
        for name, value in expected.items():
            same(row["inputs"][name], value, f"scientific input {name}")
        require(
            identity(expected["diagnostic"]) != identity(expected["confirmation"]),
            "confirmation leakage",
        )
        for purpose, field in (("investigation", "diagnostic"), ("confirmation", "confirmation")):
            condition_sha = identity(expected[field])
            reserved = decode_json(read(root, f"conditions/{arm}/{condition_sha}.json"))
            same(
                reserved,
                {
                    "schema": "nisayon.qualification.condition.v1",
                    "condition_sha256": condition_sha,
                    "first_protocol_sha256": PROTOCOL_SHA256,
                    "purpose": purpose,
                },
                "retained condition reservation",
            )
        artifacts, decision = expected_artifacts(case, config, protocol, expected)
        actions = expected_actions(config, arm, expected["history"] is None)
        same(row["artifacts"], artifacts, "independently reconstructed artifacts")
        same(row["actions"], actions, "required and reused checks")
        same(
            row["artifact_receipts"],
            {k: identity(v) for k, v in artifacts.items()},
            "artifact receipts",
        )
        same(
            row["selection_inputs"],
            {
                "code": index["sources"]["sources/handlers.py"],
                "procedure": identity(index["sources"]),
                "calibration": identity([expected["configuration"], expected["measurement"]]),
                "runtime": identity(runtime),
                "reset": identity(expected["history"]),
                "diagnostics": identity(expected["diagnostic"]),
                "scoring": identity(expected["scoring"]),
                "reference_data": identity(expected["reference_data"]),
            },
            "native selection inputs",
        )
        same(row["software_decision"], decision, "software decision")
        same(row["deployment_decision"], "unresolved", "deployment decision")
        same(
            row["execution_status"], "completed" if artifacts else "unresolved", "execution status"
        )
        if arm == "sdk":
            require(row["bundle"] not in bundles, "SDK bundle reused for different assignment")
            bundles.add(row["bundle"])
            sdk_records[(case["id"], config)] = check_sdk(root, row, index["sources"])
        else:
            require(
                row["bundle"] is None and row["bundle_sha256"] is None and row["sdk_state"] is None,
                "native arm claims SDK state or bundle",
            )
        calls[(case["id"], arm)] += row_costs(row, artifacts, wall)
        outcomes[key] = decision
        action_table[key] = actions
    require(seen == assigned, "incomplete assignment")
    for (case, config), retained in sdk_records.items():
        parent = protocol["parents"][config]
        if parent is None:
            same(
                retained["previous"],
                {
                    **retained["state"],
                    "checks": {},
                },
                "original SDK state",
            )
        else:
            same(retained["previous"], sdk_records[(case, parent)]["state"], "SDK parent history")
    require(
        all(n <= protocol["budget"]["per_case_arm_max_measurement_calls"] for n in calls.values()),
        "measurement budget exceeded",
    )
    per_arm = {}
    for arm in ARMS:
        decisions = {
            case: {config: outcomes[(case, config, arm)] for config in CONFIGS} for case in cases
        }
        per_arm[arm] = {
            "decisions": decisions,
            "assigned": len(cases) * len(CONFIGS),
            "checked_matches": len(cases) * len(CONFIGS),
            "decision_counts": dict(
                Counter(outcomes[(case, config, arm)] for case in cases for config in CONFIGS)
            ),
            "recorded_analytic_observation_calls": sum(calls[(case, arm)] for case in cases),
            "physical_measurements": 0,
            "complete_cost": None,
        }
    comparisons = {}
    for other in ("dependency_baseline", "full_rerun"):
        comparisons["sdk_" + other] = {
            "decision_matches": sum(
                outcomes[(c, v, "sdk")] == outcomes[(c, v, other)] for c in cases for v in CONFIGS
            ),
            "action_matches": sum(
                action_table[(c, v, "sdk")] == action_table[(c, v, other)]
                for c in cases
                for v in CONFIGS
            ),
            "comparisons": len(cases) * len(CONFIGS),
        }
    return {
        "schema": "nisayon.compound_change.review.v1",
        "status": "verified",
        "index_sha256": expected_sha256,
        "protocol_sha256": PROTOCOL_SHA256,
        "protocol_commit": PROTOCOL_COMMIT,
        "assignments": len(seen),
        "per_arm": per_arm,
        "comparisons": comparisons,
        "reference_witness": reference_witness(protocol),
        "costs": {
            "recorded_common": common,
            "recorded_study_wall_seconds": wall,
            "complete_cost": None,
        },
        "deployment_decision": "unresolved",
        "physical_confirmation": False,
        "limits": [
            "Independent arithmetic over authored inputs, not independent physical measurement or execution authentication.",
            "Local fresh analytic calculations are not blind or untouched evidence.",
            "Nested phase clocks are not summed; required human, physical and adoption costs remain unmeasured.",
            "Agreement with the dependency baseline does not establish a new selector or complete-cost advantage.",
        ],
    }


def reference_witness(protocol):
    case = next(row for row in protocol["cases"] if row["id"] == "interaction")
    predictions = {}
    for config in CONFIGS:
        v = case["speed"] if config in ("A", "AB") else 40
        t = case["exposure"] if config in ("B", "AB") else 10
        predictions[config] = {
            "product_um": v * t,
            "additive_um": 400 + (v - 40) * 10 + 40 * (t - 10),
        }
    return {
        "case": "interaction",
        "nominal_predictions": predictions,
        "zero_combined_query_distinguishes": False,
        "conditional_minimum_combined_diagnostic_queries": 1,
        "confirmation_is_additional": True,
        "naive_additive_decision": "adopt",
        "authored_product_decision": "reject",
        "nominal_centered_half_width_must_be_below_um": 200,
        "worst_case_center_error_and_interval_half_width_must_be_below_um": 100,
        "acceptance_rule": "The actual returned interval must lie wholly on one decision side; a precision label alone does not qualify it.",
        "scope": "Two exposed authored hypotheses and the interaction case only; not a global query optimum or competing physical law under known constant speed/exposure.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        result = verify(args.root, args.sha256)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(
            json.dumps(
                {"status": "invalid", "error": str(error), "deployment_decision": "unresolved"}
            )
        )
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
