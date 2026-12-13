"""Execute the conventional fixed campaign and the unchanged check SDK on the same plan."""

from __future__ import annotations

import gzip
import resource
import time
from pathlib import Path

import reference

from nisayon.engine import slider_native
from nisayon.engine.io import canonical_bytes, decode_json, file_digest, write_json
from nisayon.qualification import (
    DependencyModel,
    execute_checks,
    export_checks,
    inspect_check_bundle,
    inspect_checks,
)
from nisayon.qualification.conditions import reserve_conditions


def clock():
    kids = resource.getrusage(resource.RUSAGE_CHILDREN)
    return (
        time.perf_counter_ns(),
        time.process_time_ns(),
        int((kids.ru_utime + kids.ru_stime) * 1e9),
    )


def elapsed(start):
    return {
        name: x - y
        for name, x, y in zip(("wall_ns", "cpu_ns", "child_cpu_ns"), clock(), start, strict=True)
    }


def _sdk_model(path):
    spec = {
        "schema": "nisayon.qualification.dependencies.v1",
        "id": "slider-census",
        "scope": "Caller supplied finite simulation traces",
        "inputs": {
            "procedure": {"kind": "protocol", "description": "External scorer and SDK"},
            "frame": {"kind": "data", "description": "Full paired captures and binding"},
            **{
                k: {"kind": k, "description": k}
                for k in ("code", "runtime", "population", "scoring")
            },
        },
        "checks": {
            "confirm": {
                "kind": "confirmation",
                "depends_on": ["procedure", "frame", "code", "runtime", "population", "scoring"],
                "refresh": "always",
            }
        },
        "decisions": {"panel": {"description": "All assignments", "depends_on": ["confirm"]}},
        "review": None,
    }
    initial = DependencyModel.from_dict(spec)
    review = {
        "schema": "nisayon.qualification.dependency_review.v1",
        "definition_sha256": initial.definition_sha256,
        "reviewer": "authored development review",
        "coverage": "reviewed_for_declared_scope",
        "statement": "One fixed comparison with a complete input and no cross-panel reuse. The caller checks lineage and the independent primitive reading.",
    }
    target = path / "review.json"
    write_json(target, review)
    spec["review"] = {
        "definition_sha256": initial.definition_sha256,
        "reviewer": review["reviewer"],
        "artifact": {"path": target.name, "sha256": file_digest(target)},
    }
    return DependencyModel.from_dict(spec)


def confirm(context):
    frame = context.input("frame")
    for name, data in _dependencies(frame).items():
        reference.check(context.input(name) == data, "dependency " + name)
    return reference.assess(frame)


def _dependencies(frame):
    return {
        "runtime": frame["bindings"]["runtime"],
        "code": frame["bindings"]["source"],
        "scoring": frame["rule"],
        "population": frame["velocities"],
    }


def _sdk_assess(path, model, i, frame):
    evidence = path / "sdk"
    block = path / f"input-{i}.json"
    write_json(block, frame)
    out = evidence / f"stage-{i}"
    paths = {"frame": block}
    for name, data in _dependencies(frame).items():
        paths[name] = path / f"{name}-{i}.json"
        write_json(paths[name], data)
    execute_checks(
        model,
        inputs=paths,
        handlers={"confirm": confirm},
        implementation_files=[Path(reference.__file__)],
        evidence_root=evidence,
        output=out,
    )
    report = inspect_checks(evidence_root=evidence, output=out)
    reference.check("confirm" in report.get("artifacts", {}), str(report.get("errors")))
    archive = path / f"stage-{i}.nisayon.zip"
    export = export_checks(evidence_root=evidence, execution=out, output=archive)
    read = inspect_check_bundle(archive)
    reference.check(
        read["review_status"] == "verified"
        and not read["automatic_acceptance"]
        and read["bundle_sha256"] == export["bundle_sha256"]
        and read["assessment"]["review"] == report,
        "SDK check disagreement",
    )
    return report["artifacts"]["confirm"], {
        k: read[k]
        for k in ("review_status", "automatic_acceptance", "bundle_sha256", "deployment_decision")
    }


def _acquire(configs, velocities, index):
    trials = []
    for v in velocities:
        for role in ("root", "parent", "candidate"):
            config = configs[role]
            start = clock()
            trace, reset = slider_native.execute(config, v)
            cost = elapsed(start)
            if index == 5 and role == "candidate" and v == velocities[1]:
                trace["rows"][-1][0] = None
            trials.append(
                {
                    "mm_s": v,
                    "config": config,
                    "role": role,
                    "trace": trace,
                    "cost": {**cost, "reset_ns": reset},
                }
            )
    return trials


def run_fixed(out, spec, arm):
    """All three controls rerun the complete plant. No counterfactual replay."""
    began = clock()
    out = out.resolve()
    work = out / "local" / arm
    work.mkdir(parents=True)
    model = _sdk_model(work / "sdk") if arm == "sdk" else None
    reserve_conditions(
        work / "conditions",
        [
            reference.sha(v)
            for v in spec["development_mm_s"]
            + [0, 20, 40, 60, 80, 100, 120]
            + [x for p in spec["smoke"] for x in p]
        ],
        [reference.sha(v) for panel in spec["fixed"] for v in panel],
        reference.sha(spec),
    )
    bindings = slider_native.bindings()
    decisions, frames, checks, costs = [], [], [], []
    current = previous = spec["baseline"]
    setup = elapsed(began)
    for i, panel in enumerate(spec["fixed"]):
        start = clock()
        configs = reference.fixed_configs(spec, i)
        last = i == len(spec["fixed"]) - 1
        if arm != "full":
            reference.check(
                configs["parent"] == (previous if last else current), "unmatched stream"
            )
        frame = {
            "protocol": reference.sha(spec),
            "rule": spec["rules"],
            "prior": reference.sha(decisions),
            "bindings": bindings,
            "kind": "baseline" if not i else "confirmation" if last else "proposal",
            "index": i,
            "velocities": [50, *panel],
            "configs": configs,
        }
        write_json(work / f"freeze-{i}.json", frame)
        declaration = elapsed(start)
        start = clock()
        frame["trials"] = _acquire(configs, frame["velocities"], i)
        acquisition = elapsed(start)
        start = clock()
        if arm == "sdk":
            decision, check = _sdk_assess(work, model, i, frame)
            checks.append(check)
        else:
            decision = reference.assess(frame)
        if not last and decision["status"] == "supported":
            previous, current = current, configs["candidate"]
        decisions.append(decision)
        frames.append(frame)
        write_json(work / f"decision-{i}.json", decision)
        costs.append(
            {
                "declare": declaration,
                "acquire": acquisition,
                "decision_and_local_review": elapsed(start),
            }
        )
    start = clock()
    # Preserve a data-only copy. Original SDK archives contain absolute local paths.
    path = out / (arm + ".json.gz")
    with path.open("xb") as file:
        file.write(gzip.compress(canonical_bytes(frames), compresslevel=1, mtime=0))
    export = elapsed(start)
    start = clock()
    captured = decode_json(gzip.decompress(path.read_bytes()))
    reference.check(reference.verify_fixed(captured, spec) == decisions, "independent readback")
    review = elapsed(start)
    return {
        "arm": arm,
        "decisions": decisions,
        "sdk_checks": checks,
        "sha256": file_digest(path),
        "cost": {
            "setup": setup,
            "phases": costs,
            "export": export,
            "review": review,
            "inclusive": elapsed(began),
        },
    }
