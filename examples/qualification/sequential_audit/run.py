"""Run all assigned arms, including actual SDK checks and fresh software sentinels."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import provider
import verify
from contract import read
from fixture import HERE, METHOD, ORDERS, PROTOCOL, assignment, study

from nisayon.engine.io import digest, file_digest, write_json
from nisayon.qualification import DependencyModel, EvidenceState, execute_checks, export_checks
from nisayon.qualification.conditions import reserve_conditions
from nisayon.qualification.context import tool_identity


def travel(config, speed):
    return speed * (2 if "A" in config else 1) * (20 if "B" in config else 10)


def label_one(runtime, control, episode, pin):
    """Compute one inspection on demand. The decision procedure receives only its label."""
    i = int(episode.removeprefix("episode-"))
    distance = travel(runtime["config"], 40 if i < runtime["r"] else 30)
    outcome = "failure" if distance > 1400 else "success"
    if control == "one_wrong" and i == 0:
        outcome = "success"
    if control == "ambiguous" and outcome == "success":
        outcome = "unclear"
    if control in ("unmeasured", "invalid"):
        outcome = control
    return {
        "plan_sha256": pin,
        "episode_id": episode,
        "outcome": outcome,
        "reference_sha256": digest([episode, distance, control])
        if control not in ("unmeasured", "invalid")
        else None,
    }


def acquire(plan, runtime, reference, *, native, journal):
    pin = digest(plan)
    rows = []
    while True:
        status = (
            verify.recompute(plan, rows, pin)
            if native
            else provider.assess(plan, rows, expected_sha256=pin)
        )
        if status["next_episode_id"] is None:
            return rows
        step = journal / f"{len(rows):03}"
        write_json(
            step / "request.json", {"episode_id": status["next_episode_id"], "plan_sha256": pin}
        )
        label = label_one(runtime, reference, status["next_episode_id"], pin)
        write_json(step / "label.json", label)
        rows.append(label)


def sentinel(condition, scoring):
    speed = condition["base_speed"]
    value = None if speed is None else travel(condition["config"], speed)
    return {
        "condition_sha256": digest(condition),
        "travel_um": value,
        "verdict": "unresolved"
        if value is None
        else "supported"
        if value <= scoring["sentinel_limit_um"]
        else "rejected",
    }


def combine(score, fresh):
    results = (score["verdict"], fresh["verdict"])
    return {
        "verdict": "unresolved"
        if "unresolved" in results
        else "rejected"
        if "rejected" in results
        else "supported",
        "scope": "authored_inspection_only",
        "deployment_decision": "unresolved",
    }


def observe(ctx):
    return acquire(
        ctx.input("population"),
        ctx.input("runtime"),
        ctx.input("reference"),
        native=False,
        journal=ctx.directory / "journal",
    )


def score(ctx):
    plan = ctx.input("population")
    return provider.assess(plan, ctx.upstream("observe"), expected_sha256=digest(plan))


def confirm(ctx):
    return sentinel(ctx.input("sentinel"), ctx.input("scoring"))


def review(ctx):
    return combine(ctx.upstream("score"), ctx.upstream("confirm"))


def reviewed_model(root):
    kinds = {
        "procedure": "protocol",
        "code": "code",
        "runtime": "runtime",
        "population": "population",
        "reference": "data",
        "sentinel": "data",
        "scoring": "scoring",
        "display": "data",
    }
    checks = {
        "observe": ("observation", ["procedure", "code", "runtime", "population", "reference"]),
        "score": ("analysis", ["procedure", "observe", "population"]),
        "confirm": (
            "confirmation",
            ["procedure", "code", "runtime", "sentinel", "scoring", "score"],
        ),
        "review": ("review", ["procedure", "score", "confirm"]),
    }
    declaration = {
        "schema": "nisayon.qualification.dependencies.v1",
        "id": "accepted-frame",
        "scope": "Authored inspection arithmetic with a separate mandatory software check",
        "inputs": {k: {"kind": v, "description": k} for k, v in kinds.items()},
        "checks": {
            k: {
                "kind": kind,
                "depends_on": deps,
                "refresh": "always" if k == "confirm" else "on_change",
            }
            for k, (kind, deps) in checks.items()
        },
        "decisions": {
            "inspection": {"description": "Conditional finite frame", "depends_on": ["review"]}
        },
        "review": None,
    }
    base = DependencyModel.from_dict(declaration)
    path = root / "review.json"
    identity = {
        "definition_sha256": base.definition_sha256,
        "reviewer": "authored development review",
    }
    write_json(
        path,
        {
            "schema": "nisayon.qualification.dependency_review.v1",
            **identity,
            "coverage": "reviewed_for_declared_scope",
            "statement": "Frame, reference and rule bind acquisition. The separate sentinel is executed every time. No physical or owner approval.",
        },
    )
    declaration["review"] = {
        **identity,
        "artifact": {"path": path.name, "sha256": file_digest(path)},
    }
    return DependencyModel.from_dict(declaration)


def native(values, prior, full, sources, journal):
    plan = values["population"]
    key = digest([sources, plan, values["runtime"], values["reference"]])
    reuse = (
        not full and prior and prior["key"] == key and digest(prior["results"]) == prior["receipt"]
    )
    if reuse:
        labels, result = prior["results"]
    else:
        labels = acquire(plan, values["runtime"], values["reference"], native=True, journal=journal)
        result = verify.recompute(plan, labels, digest(plan))
    fresh = sentinel(values["sentinel"], values["scoring"])
    artifacts = {
        "observe": labels,
        "score": result,
        "confirm": fresh,
        "review": combine(result, fresh),
    }
    actions = {
        "observe": "reuse" if reuse else "run",
        "score": "reuse" if reuse else "run",
        "confirm": "run",
        "review": "run",
    }
    saved = {"key": key, "results": [labels, result], "receipt": digest([labels, result])}
    return artifacts, actions, saved


def run(out):
    begin = time.perf_counter()
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    protocol = study()
    orders = read(HERE / "orders.json", pin=ORDERS)
    sources = {
        name: file_digest(HERE / name)
        for name in (
            "run.py",
            "contract.py",
            "fixture.py",
            "provider.py",
            "verify.py",
            "recheck.py",
        )
    }
    write_json(
        out / "freeze.json",
        {
            "protocol": PROTOCOL,
            "draws": ORDERS,
            "source_sha256": sources,
            "sdk_sha256": digest(tool_identity()),
        },
    )
    root = out / "evidence"
    model = reviewed_model(root)
    setup = time.perf_counter() - begin
    rows = []
    prior = {}
    for case in protocol["cases"]:
        case_id = case[0]
        for arm in protocol["methods"]:
            start = time.perf_counter()
            values = assignment(case, METHOD[arm], orders, provider.LOADED_ID)
            plan = values["population"]
            if case[3] is not None:
                reserve_conditions(
                    out / "conditions" / arm,
                    [v["execution_sha256"] for v in plan["audit"]["frame"]],
                    [digest(values["sentinel"])],
                    PROTOCOL,
                )
            bundle_sha = None
            if arm.startswith("sdk_"):
                paths = {"code": HERE / "provider.py"}
                for key, value in values.items():
                    paths[key] = out / "inputs" / arm / case_id / (key + ".json")
                    write_json(paths[key], value)
                execution = root / arm / case_id
                report = execute_checks(
                    model,
                    inputs=paths,
                    evidence_root=root,
                    output=execution,
                    previous=prior.get(arm),
                    implementation_files=[HERE / name for name in sources],
                    handlers={
                        "observe": observe,
                        "score": score,
                        "confirm": confirm,
                        "review": review,
                    },
                )
                if report["status"] != "completed":
                    raise ValueError(report["errors"])
                prior[arm] = EvidenceState.from_dict(report["state"])
                actions = {a["check"]: a["action"] for a in report["attempts"]}
                artifacts = {k: read(execution / "checks" / k / "result.json") for k in actions}
                archive = out / "bundles" / arm / f"{case_id}.zip"
                archive.parent.mkdir(parents=True, exist_ok=True)
                bundle_sha = export_checks(evidence_root=root, execution=execution, output=archive)[
                    "bundle_sha256"
                ]
            else:
                artifacts, actions, prior[arm] = native(
                    values, prior.get(arm), arm == "full", sources, out / "native" / arm / case_id
                )
            packet = {
                "plan": plan,
                "labels": artifacts["observe"],
                "assessment": artifacts["score"],
            }
            write_json(out / "records" / arm / f"{case_id}.json", packet)
            rows.append(
                {
                    "case": case_id,
                    "arm": arm,
                    "plan_sha256": digest(plan),
                    "record_sha256": digest(packet),
                    "bundle_sha256": bundle_sha,
                    "actions": actions,
                    "confirm": artifacts["confirm"],
                    "review": artifacts["review"],
                    "wall_seconds": time.perf_counter() - start,
                }
            )
    if sources != {name: file_digest(HERE / name) for name in sources}:
        raise ValueError("Source changed during comparison")
    index = {
        "freeze_sha256": file_digest(out / "freeze.json"),
        "setup_seconds": setup,
        "rows": rows,
        "elapsed_before_review_seconds": time.perf_counter() - begin,
    }
    write_json(out / "index.json", index)
    return file_digest(out / "index.json")


def main():
    from recheck import check

    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    pin = run(args.out)
    start = time.perf_counter()
    result = check(args.out, pin)
    write_json(args.out / "report.json", result)
    print(
        json.dumps(
            {
                "index_sha256": pin,
                "per_arm": result["per_arm"],
                "review_seconds": time.perf_counter() - start,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
