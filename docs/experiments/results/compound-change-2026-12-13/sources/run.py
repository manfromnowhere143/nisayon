"""One authored compounded-change comparison through the existing SDK."""

from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import sys
import time
from pathlib import Path

from nisayon.engine.io import digest, file_digest, write_json
from nisayon.qualification import (
    DependencyModel,
    EvidenceState,
    execute_checks,
    explain_check_bundle,
    export_checks,
    inspect_checks,
)
from nisayon.qualification.conditions import reserve_conditions

HERE = Path(__file__).resolve().parent
PROTOCOL_SHA = "9769d19f6bb7534ca57d9c1d0f41e110c0484a345cf5fc6ac91b48d0d684b953"
PROTOCOL_COMMIT = "efa89ed68b425f4a5cc48e7bed2e11ef49df7120"
NATIVE = HERE.parent / "applicability/native_selector.py"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def definition():
    kinds = {
        "procedure": "protocol",
        "code": "code",
        "runtime": "runtime",
        "reference_data": "data",
        "configuration": "data",
        "measurement": "data",
        "history": "state",
        "diagnostic": "data",
        "confirmation": "data",
        "scoring": "scoring",
        "population": "population",
    }
    common = ["procedure", "code", "runtime"]
    observation = common + ["configuration", "measurement", "history"]
    checks = {
        "reference": ("observation", common + ["reference_data"], "on_change"),
        "observe": ("observation", observation + ["diagnostic"], "on_change"),
        "score": ("analysis", ["procedure", "observe", "scoring"], "on_change"),
        "fresh_observe": ("observation", observation + ["confirmation", "population"], "always"),
        "fresh_score": ("analysis", ["procedure", "fresh_observe", "scoring"], "on_change"),
        "confirm": (
            "confirmation",
            ["procedure", "fresh_score", "diagnostic", "confirmation", "population"],
            "always",
        ),
        "review": ("review", ["procedure", "reference", "score", "confirm"], "on_change"),
    }
    return {
        "schema": "nisayon.qualification.dependencies.v1",
        "id": "authored-compound-exposure-travel",
        "scope": "Six authored cases; original reference fixed; no physical transfer",
        "inputs": {k: {"kind": v, "description": k} for k, v in kinds.items()},
        "checks": {
            k: {"kind": kind, "depends_on": deps, "refresh": refresh}
            for k, (kind, deps, refresh) in checks.items()
        },
        "decisions": {
            "finite_relation": {
                "description": "Frozen bounded exposure-travel relation",
                "depends_on": ["review"],
            }
        },
        "review": None,
    }


def reviewed_model(root):
    value = definition()
    model = DependencyModel.from_dict(value)
    review = {
        "schema": "nisayon.qualification.dependency_review.v1",
        "definition_sha256": model.definition_sha256,
        "reviewer": "authored development review",
        "coverage": "reviewed_for_declared_scope",
        "statement": "Full declared configuration, uncertainty and history bind both observation phases. No multi-parent splice or physical equivalence. Source review is development work, not independent approval.",
    }
    path = root / "model-review.json"
    write_json(path, review)
    value["review"] = {
        "definition_sha256": model.definition_sha256,
        "reviewer": review["reviewer"],
        "artifact": {"path": path.name, "sha256": file_digest(path)},
    }
    return DependencyModel.from_dict(value)


def inputs_for(protocol, case, config):
    speed = case["speed"] if config in ("A", "AB") else 40
    exposure = case["exposure"] if config in ("B", "AB") else 10
    sequence = {
        "original": ["original"],
        "A": ["original", "A"],
        "B": ["original", "B"],
        "AB": ["original", "A", "AB"],
    }[config]
    history = {
        "sequence": sequence,
        "reset": "authored stateless endpoint calculation",
        "physical_state_measured": False,
    }
    if case["history"] == "unknown" and config == "AB":
        history = None

    def condition(phase, position):
        return {
            "case": case["id"],
            "configuration": config,
            "phase": phase,
            "initial_position_um": position,
        }

    return {
        "configuration": {"speed_mm_s": speed, "exposure_ms": exposure},
        "history": history,
        "diagnostic": condition("diagnostic", protocol["measurement"]["diagnostic_start_um"]),
        "confirmation": condition("confirmation", protocol["measurement"]["confirmation_start_um"]),
        "reference_data": protocol["reference"],
        "scoring": protocol["reference"],
        "measurement": {
            "contract": protocol["measurement"],
            "error_um": case["error_um"],
            "combined_status": case["combined_status"],
        },
        "population": {
            "scope": "six authored development cases",
            "physical_population_qualified": False,
        },
        "runtime": {
            "python": platform.python_version(),
            "implementation": sys.implementation.name,
            "scope": "offline analytic fixture",
        },
    }


class NativeContext:
    """Fixed study adapter; the existing native selector chooses the two reusable checks."""

    def __init__(self, inputs, artifacts):
        self.inputs, self.artifacts = inputs, artifacts

    def input(self, key):
        return json.loads(json.dumps(self.inputs[key]))

    def upstream(self, key):
        return json.loads(json.dumps(self.artifacts[key]))


def native_run(inputs, handlers, selector, previous, full, identities):
    started = time.perf_counter()
    if inputs["history"] is None:
        return {}, {}, 0.0, time.perf_counter() - started
    old = previous["selection_inputs"] if previous else {}
    available = {
        k
        for k, v in (previous["artifacts"] if previous else {}).items()
        if previous["artifact_receipts"].get(k) == digest(v)
    }
    proposed = {
        "code": identities["code"],
        "procedure": identities["procedure"],
        "calibration": digest([inputs["configuration"], inputs["measurement"]]),
        "runtime": digest(inputs["runtime"]),
        "reset": digest(inputs["history"]),
        "diagnostics": digest(inputs["diagnostic"]),
        "scoring": digest(inputs["scoring"]),
        "reference_data": digest(inputs["reference_data"]),
    }
    selection = selector.required(old, proposed, available)
    reference_inputs = ("code", "procedure", "runtime", "reference_data")
    reference_reuse = "reference" in available and all(
        old.get(k) == proposed[k] for k in reference_inputs
    )
    actions = {
        "reference": "reuse" if reference_reuse and not full else "run",
        "observe": "run" if full else selection["observe"],
        "score": "run" if full else selection["score"],
        "fresh_observe": "run",
        "fresh_score": "run",
        "confirm": "run",
        "review": "run",
    }
    selected = time.perf_counter() - started
    artifacts = {}
    execution_started = time.perf_counter()
    for key, action in actions.items():
        artifacts[key] = (
            previous["artifacts"][key]
            if action == "reuse"
            else handlers[key](NativeContext(inputs, artifacts))
        )
    return artifacts, actions, selected, time.perf_counter() - execution_started


def selection_inputs(inputs, identities):
    return {
        "code": identities["code"],
        "procedure": identities["procedure"],
        "calibration": digest([inputs["configuration"], inputs["measurement"]]),
        "runtime": digest(inputs["runtime"]),
        "reset": digest(inputs["history"]),
        "diagnostics": digest(inputs["diagnostic"]),
        "scoring": digest(inputs["scoring"]),
        "reference_data": digest(inputs["reference_data"]),
    }


def run_study(out: Path, *, verify_result=True):
    begin = time.perf_counter()
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    if file_digest(HERE / "protocol.json") != PROTOCOL_SHA:
        raise ValueError("Frozen protocol differs; do not generate outcomes")
    protocol = json.loads((HERE / "protocol.json").read_text())
    shutil.copyfile(HERE / "protocol.json", out / "protocol.json")
    source_files = {
        "run.py": HERE / "run.py",
        "handlers.py": HERE / "handlers.py",
        "verify.py": HERE / "verify.py",
        "native_selector.py": NATIVE,
    }
    sources = {}
    (out / "sources").mkdir()
    for name, path in source_files.items():
        target = out / "sources" / name
        shutil.copyfile(path, target)
        sources[target.relative_to(out).as_posix()] = file_digest(target)
    # Source and protocol identity are retained before loading handlers or producing data.
    write_json(
        out / "source-freeze.json",
        {
            "protocol_sha256": PROTOCOL_SHA,
            "protocol_commit": PROTOCOL_COMMIT,
            "sources": sources,
            "outcomes_generated": False,
        },
    )
    handlers = module("_compound_handlers", HERE / "handlers.py").HANDLERS
    selector = module("_compound_native_selector", NATIVE)
    evidence = out / "evidence"
    evidence.mkdir()
    model_start = time.perf_counter()
    model = reviewed_model(evidence)
    model_seconds = time.perf_counter() - model_start
    write_json(out / "dependency-model.json", model.record())
    identities = {"code": file_digest(HERE / "handlers.py"), "procedure": digest(sources)}
    intake_seconds = time.perf_counter() - begin
    index_rows = []
    cases = {c["id"]: c for c in protocol["cases"]}
    order = (
        protocol["assignment"]["development"]
        + protocol["assignment"]["reserved_development_results"]
    )
    for case_id in order:
        case = cases[case_id]
        for arm in protocol["execution"]["arms"]:
            previous = {}
            for config in protocol["configs"]:
                if time.perf_counter() - begin > protocol["budget"]["wall_seconds"]:
                    raise RuntimeError("Frozen wall budget exhausted; partial artifacts retained")
                row_begin = time.perf_counter()
                inputs = inputs_for(protocol, case, config)
                reserve_conditions(
                    out / "conditions" / arm,
                    [digest(inputs["diagnostic"])],
                    [digest(inputs["confirmation"])],
                    PROTOCOL_SHA,
                )
                parent = protocol["parents"][config]
                prior = previous.get(parent)
                paths = {}
                for key, value in inputs.items():
                    path = out / "inputs" / arm / case_id / config / f"{key}.json"
                    if value is not None:
                        write_json(path, value)
                    paths[key] = path if value is not None else None
                paths["code"] = HERE / "handlers.py"
                export_seconds = 0.0
                bundle = bundle_sha = None
                if arm == "sdk":
                    execution = evidence / arm / case_id / config
                    exec_start = time.perf_counter()
                    executed = execute_checks(
                        model,
                        inputs=paths,
                        handlers=handlers,
                        implementation_files=[HERE / "run.py", HERE / "handlers.py", NATIVE],
                        evidence_root=evidence,
                        output=execution,
                        previous=EvidenceState.from_dict(prior["sdk_state"]) if prior else None,
                    )
                    inspection = inspect_checks(evidence_root=evidence, output=execution)
                    execution_seconds = time.perf_counter() - exec_start
                    artifacts = inspection.get("artifacts", {})
                    actions = {a["check"]: a["action"] for a in executed["attempts"]}
                    selected_seconds = None
                    bundle_path = out / "bundles" / case_id / f"{config}.zip"
                    bundle_path.parent.mkdir(parents=True, exist_ok=True)
                    export_start = time.perf_counter()
                    exported = export_checks(
                        evidence_root=evidence, execution=execution, output=bundle_path
                    )
                    explanation = explain_check_bundle(
                        bundle_path, expected_sha256=exported["bundle_sha256"]
                    )
                    write_json(out / "explanations" / case_id / f"{config}.json", explanation)
                    export_seconds = time.perf_counter() - export_start
                    bundle, bundle_sha = (
                        bundle_path.relative_to(out).as_posix(),
                        exported["bundle_sha256"],
                    )
                    sdk_state = executed["state"]
                    execution_status = executed["status"]
                else:
                    artifacts, actions, selected_seconds, execution_seconds = native_run(
                        inputs, handlers, selector, prior, arm == "full_rerun", identities
                    )
                    sdk_state = None
                    execution_status = "unresolved" if inputs["history"] is None else "completed"
                decision = artifacts.get("review", {}).get("software_decision", "unresolved")
                row = {
                    "case": case_id,
                    "config": config,
                    "arm": arm,
                    "inputs": inputs,
                    "artifacts": artifacts,
                    "actions": actions,
                    "execution_status": execution_status,
                    "software_decision": decision,
                    "deployment_decision": "unresolved",
                    "bundle": bundle,
                    "bundle_sha256": bundle_sha,
                    "sdk_state": sdk_state,
                    "selection_inputs": selection_inputs(inputs, identities),
                    "artifact_receipts": {k: digest(v) for k, v in artifacts.items()},
                    "costs": {
                        "selection_seconds": selected_seconds,
                        "execution_seconds": execution_seconds,
                        "portable_export_seconds": export_seconds,
                        "row_wall_seconds": time.perf_counter() - row_begin,
                        "analytic_observation_calls": sum(
                            actions.get(k) == "run" for k in ("observe", "fresh_observe")
                        ),
                        "observed_intervals": sum(
                            artifacts.get(k, {}).get("bounded", {}).get("status") == "observed"
                            for k in ("observe", "fresh_observe")
                        ),
                        "physical_measurements": 0,
                        "complete_cost": None,
                    },
                }
                path = out / "records" / arm / case_id / f"{config}.json"
                write_json(path, row)
                # Read the retained bytes used for later baseline reuse, not an unrecorded mutable object.
                previous[config] = json.loads(path.read_text())
                index_rows.append(
                    {
                        "case": case_id,
                        "config": config,
                        "arm": arm,
                        "path": path.relative_to(out).as_posix(),
                        "sha256": file_digest(path),
                    }
                )
    index = {
        "schema": "nisayon.compound_change.study.v1",
        "protocol_sha256": PROTOCOL_SHA,
        "protocol_commit": PROTOCOL_COMMIT,
        "sources": sources,
        "rows": index_rows,
        "costs": {
            "intake_setup_seconds": intake_seconds,
            "dependency_declaration_check_seconds": model_seconds,
            "active_human_seconds": None,
            "physical_setup_reset_measurement_seconds": None,
            "maintenance_seconds": None,
            "complete_cost": None,
        },
        "wall_seconds": time.perf_counter() - begin,
    }
    write_json(out / "index.json", index)
    index_sha = file_digest(out / "index.json")
    offline_review_seconds = None
    if verify_result:
        verifier = module("_compound_verifier", HERE / "verify.py")
        started = time.perf_counter()
        verified = verifier.verify(out, index_sha)
        offline_review_seconds = time.perf_counter() - started
        write_json(
            out / "verification.json",
            {**verified, "offline_review_seconds": offline_review_seconds},
        )
    workflow_seconds = time.perf_counter() - begin
    if workflow_seconds > protocol["budget"]["wall_seconds"]:
        raise RuntimeError("Frozen wall budget exhausted during review; records retained")
    result = {
        "output": str(out),
        "index_sha256": index_sha,
        "rows": len(index_rows),
        "production_wall_seconds": index["wall_seconds"],
        "offline_review_seconds": offline_review_seconds,
        "workflow_wall_seconds": workflow_seconds if verify_result else None,
        "timing_scope": "run_study entry through verification; excludes process/import/setup and final receipt serialization; phase clocks are nested",
        "verification": "passed" if verify_result else "not_requested",
    }
    write_json(out / "receipt.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run_study(args.out), indent=2))


if __name__ == "__main__":
    main()
