"""Necessary field coverage for native Lift intake. No run or policy adjudication."""

from __future__ import annotations

import math
import re
from collections.abc import Callable

from .schema import Malformed, mapping, sequence, string

_SHA = re.compile("[0-9a-f]{64}")


def _pin(value: object) -> bool:
    return isinstance(value, str) and _SHA.fullmatch(value) is not None


def _number(value: object) -> bool:
    return type(value) is int or (type(value) is float and math.isfinite(value))


def _named(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_membership(document: dict, by_id: dict[str, dict], gap: Callable[..., None]) -> None:
    """Check declared inclusion. Only the full evaluator can validate a cancellation."""
    declared = sequence(document.get("assignments", []), "assignments")
    names = set()
    for i, item in enumerate(declared):
        path = f"assignments[{i}]"
        name = string(mapping(item, path), "run_id", path)
        if name in names:
            gap("condition", path, "duplicate assignment", invalid=True)
        names.add(name)
        if name not in by_id:
            gap("condition", path, f"missing run {name}")
            continue
        run = by_id[name]
        if (
            item.get("role") != run.get("assignment_role")
            or type(item.get("seed")) is not int
            or type(run.get("seed")) is not int
            or item["seed"] != run["seed"]
            or item.get("mode") != run.get("plan_id")
        ):
            gap("condition", path, "run and assignment disagree", invalid=True)
    for name in by_id:
        if name not in names:
            gap("condition", "assignments", f"run {name} has no assignment", invalid=True)

    conf = mapping(document.get("confirmation", {}), "confirmation")
    if not _pin(conf.get("candidate_sha256")) or not _pin(conf.get("protocol_sha256")):
        gap("frozen_candidate", "confirmation", "missing candidate or protocol identity")
    conditions = sequence(conf.get("condition_ids", []), "confirmation.condition_ids")
    if (
        not conditions
        or not all(map(_named, conditions))
        or len(set(conditions)) != len(conditions)
    ):
        gap("condition", "confirmation.condition_ids", "need distinct declared conditions")
        return
    # Legacy lists pair by position. Explicit assignments pair by their own IDs
    # and must have the same membership as each supplied list (first_case.py).
    sides = ("reference", "candidate")
    groups = {}
    for side in sides:
        key = f"{side}_run_ids"
        group = sequence(conf.get(key, []), f"confirmation.{key}")
        if not all(map(_named, group)) or len(group) != len(set(group)):
            gap("condition", f"confirmation.{key}", "invalid or repeated run", invalid=True)
            return
        groups[side] = group
    refs, candidates = groups.values()
    if len(refs) != len(candidates):
        gap("condition", "confirmation", "unequal pair lists", invalid=True)
        return
    pairs = conf.get("assignments")
    pair_path = "assignments" if pairs is not None else "reference_run_ids"
    if pairs is None:
        pairs = [
            dict(
                reference_run_id=r,
                candidate_run_id=c,
                condition_id=by_id.get(r, {}).get("condition_id"),
            )
            for r, c in zip(refs, candidates, strict=True)
        ]
    else:
        sequence(pairs, "confirmation.assignments")
        for side, group in groups.items():
            ids = [string(mapping(pair, "pair"), f"{side}_run_id", "pair") for pair in pairs]
            if group and sorted(ids) != sorted(group):
                gap("condition", "confirmation.assignments", "pair lists disagree", invalid=True)
    seen = set()
    used = set()
    for index, pair in enumerate([*pairs, conf.get("reproduction", {})]):
        fresh = index < len(pairs)
        path = f"confirmation.{pair_path}[{index}]" if fresh else "confirmation.reproduction"
        condition = mapping(pair, path).get("condition_id")
        if not _named(condition):
            gap("condition", path, "missing pair condition")
            continue
        if condition in seen:
            gap("condition", path, "repeated condition", invalid=True)
        if fresh:
            seen.add(condition)
        starts = set()
        for side in sides:
            name = pair.get(f"{side}_run_id")
            if not _named(name) or name not in by_id:
                gap("condition", path, f"missing {side} run")
                continue
            run = by_id[name]
            if name in used or run.get("condition_id") != condition:
                gap(
                    "condition", path, "run repeated or assigned to another condition", invalid=True
                )
            used.add(name)
            initial = run.get("initial_state_sha256")
            if _pin(initial):
                starts.add(initial)
            if side == "candidate" and run.get("candidate_sha256") != conf.get("candidate_sha256"):
                gap("frozen_candidate", path, "candidate identity differs", invalid=True)
        if len(starts) > 1:
            gap(
                "initial_state",
                path,
                f"paired initial states differ for {condition!r} "
                f"({pair['reference_run_id']!r}, {pair['candidate_run_id']!r})",
                invalid=True,
            )
    if seen != set(conditions):
        gap("condition", "confirmation.condition_ids", "pairs do not cover the declared panel")


def inspect_native(document: dict) -> dict:
    """Scan each recorded step once. Bound the report by the number of field roles."""
    runs = sequence(document.get("runs"), "runs")
    if not runs:
        raise Malformed("runs", "no run")
    predicates = mapping(
        mapping(document.get("case", {}), "case").get("predicates", {}), "predicates"
    )
    dimension = predicates.get("action_dimension")
    issues: dict[tuple[str, str], dict] = {}
    by_id: dict[str, dict] = {}
    rows = 0

    def gap(role: str, path: str, reason: str, *, invalid: bool = False) -> None:
        # Keep the first witness of each severity. An earlier omission must
        # never hide a later contradiction in the same field.
        status = "inconsistent" if invalid else "incomplete"
        if (role, status) not in issues:
            issues[role, status] = dict(check=role, status=status, detail=f"{path}: {reason}")

    def missing(role: str, key: str, *, invalid: bool = False) -> None:
        gap(role, f"{path}.trace[{j}].{key}", "missing or malformed", invalid=invalid)

    for key, role in (
        ("min_cube_height_m", "task_outcome_measurement"),
        ("progress_minimum_gain_m", "progress_measurement"),
        ("control_period_s", "simulation_clock"),
        ("control_period_tolerance_s", "simulation_clock"),
        ("max_observation_age_s", "acquisition_stamps"),
    ):
        if not _number(predicates.get(key)):
            gap(role, "case.predicates." + key, "missing frozen threshold")

    if (
        type(dimension) is not int
        or dimension < 1
        or not _number(predicates.get("max_abs_executed_action"))
        or predicates["max_abs_executed_action"] <= 0
    ):
        gap("action", "case.predicates", "missing action dimension or bound")
    manifest = document.get("artifact_manifest")
    if (
        not isinstance(manifest, dict)
        or not _pin(manifest.get("sha256"))
        or not _named(manifest.get("path"))
    ):
        gap("artifact_manifest", "artifact_manifest", "missing manifest identity")

    for i, run in enumerate(runs):
        path = f"runs[{i}]"
        mapping(run, path)
        name = string(run, "id", path)
        if name in by_id:
            gap("condition", path, f"duplicate run {name}", invalid=True)
        by_id[name] = run
        if run.get("measurement_status") != "observed":
            gap(
                "task_outcome_measurement",
                path,
                "measurement not observed",
                invalid=run.get("measurement_status") == "invalid",
            )
        initial = run.get("initial_state_sha256")
        previous = initial if _pin(initial) else None
        if not _named(run.get("reset_id")) or previous is None:
            gap("initial_state", path, "missing reset state")
        if not isinstance(run.get("policy_state_reset"), dict) or not _named(
            run["policy_state_reset"].get("status")
        ):
            gap("policy_state", path, "missing policy reset")
        if not all(
            _pin(run.get(key))
            for key in (
                "execution_identity_sha256",
                "policy_sha256",
                "configuration_sha256",
                "dependencies_sha256",
                "code_sha256",
            )
        ):
            gap("identity_digest", path, "incomplete execution identities")
        if not _named(run.get("condition_id")) or not _named(run.get("assignment_role")):
            gap("condition", path, "missing condition or role")
        if run.get("process_status") != "completed":
            gap("trace", path, "process did not complete")
        if not _named(run.get("execution_mode")):
            gap("execution_mode", path, "missing execution mode")
        trace = sequence(run.get("trace", []), path + ".trace")
        if not trace:
            gap("trace", path, "empty trace", invalid=True)
            continue
        rows += len(trace)
        components = None
        for j, row in enumerate(trace):
            if not isinstance(row, dict):
                raise Malformed(f"{path}.trace[{j}]", "expected a step")

            if type(row.get("step")) is not int or row["step"] != j:
                missing("trace", "step", invalid=True)
            if type(row.get("task_success")) is not bool:
                missing("task_outcome_measurement", "task_success")
            if not _number(row.get("cube_height_m")):
                missing("progress_measurement", "cube_height_m")
            action = row.get("executed_action")
            if (
                not isinstance(action, list)
                or len(action) != dimension
                or not all(map(_number, action))
            ):
                missing("action", "executed_action")
            if not _pin(row.get("observation_sha256")):
                missing("observation", "observation_sha256")
            if not _pin(row.get("policy_state_sha256")):
                missing("policy_state", "policy_state_sha256")
            # Only two valid digests can contradict each other. A gap breaks
            # one link, then the next recorded output starts a new comparison.
            before = row.get("state_before_sha256")
            if not _pin(before):
                missing("state", "state_before_sha256")
            elif previous is not None and before != previous:
                gap(
                    "state",
                    f"{path}.trace[{j}].state_before_sha256",
                    "differs from previous state_after_sha256"
                    if j
                    else "differs from initial_state_sha256",
                    invalid=True,
                )
            after = row.get("state_after_sha256")
            previous = after if _pin(after) else None
            if previous is None:
                missing("state", "state_after_sha256")
            for clock in ("action_sim_time_s", "next_sim_time_s"):
                if not _number(row.get(clock)):
                    missing("simulation_clock", clock)
            capture = row.get("observation_capture")
            stamps = capture.get("components") if isinstance(capture, dict) else None
            if not isinstance(stamps, dict) or not stamps:
                missing("acquisition_stamps", "observation_capture.components")
                continue
            if components is None:
                components = stamps.keys()
            if stamps.keys() != components:
                missing("acquisition_stamps", "observation_capture.components")
            for component, stamp in stamps.items():
                if not isinstance(stamp, dict) or not _number(stamp.get("simulation_s")):
                    missing(
                        "acquisition_stamps",
                        f"observation_capture.components.{component}.simulation_s",
                    )
                    break
        # Lift records the final step's success in the run summary. A disagreement
        # can expose a dropped suffix. Agreement cannot prove that no rows were lost.
        outcome = run.get("task_outcome")
        final = trace[-1].get("task_success")
        if outcome not in ("completed", "failed"):
            gap("task_outcome_measurement", path + ".task_outcome", "missing terminal outcome")
        elif type(final) is bool and final != (outcome == "completed"):
            gap(
                "task_outcome_measurement",
                path + ".task_outcome",
                "outcome disagrees with final task_success",
                invalid=True,
            )
    _check_membership(document, by_id, gap)
    return {"runs": len(runs), "steps": rows, "issues": list(issues.values())}
