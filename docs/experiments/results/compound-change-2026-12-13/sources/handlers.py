"""Authored endpoint observations; no camera, policy or physical-state claim."""

from dataclasses import asdict

from nisayon.engine.io import digest
from nisayon.instrumentation.measurement import BoundedObservation, compare_upper_bound


def reference(ctx):
    return {"reference": ctx.input("reference_data"), "origin": "frozen authored reference"}


def observation(ctx, phase):
    condition = ctx.input("diagnostic" if phase == "diagnostic" else "confirmation")
    config = ctx.input("configuration")
    measurement = ctx.input("measurement")
    status = measurement["combined_status"] if condition["configuration"] == "AB" else "observed"
    # Distinct initial positions exercise actual new endpoint calculations.
    start = condition["initial_position_um"]
    end = start + config["speed_mm_s"] * config["exposure_ms"]
    raw = (
        {"start_um": start, "end_um": end, "travel_um": end - start, "origin": "analytic_fixture"}
        if status == "observed"
        else None
    )
    error = measurement["error_um"]
    bound = BoundedObservation(
        measurand="exposure_travel",
        unit="um",
        frame="conveyor_axis",
        lower=end - start - error if raw else None,
        upper=end - start + error if raw else None,
        method="authored_integer_endpoints",
        calibration_sha256=digest(measurement["contract"]),
        raw_sha256=digest(raw),
        status=status,
    )
    return {"condition": condition, "configuration": config, "raw": raw, "bounded": asdict(bound)}


def observe(ctx):
    return observation(ctx, "diagnostic")


def fresh_observe(ctx):
    return observation(ctx, "confirmation")


def assess(ctx, check):
    limit = ctx.input("scoring")["limit_um"]
    verdict = compare_upper_bound(
        BoundedObservation(**ctx.upstream(check)["bounded"]),
        maximum=limit,
        measurand="exposure_travel",
        unit="um",
        frame="conveyor_axis",
    )
    return {"verdict": verdict, "limit_um": limit}


def score(ctx):
    return assess(ctx, "observe")


def fresh_score(ctx):
    return assess(ctx, "fresh_observe")


def confirm(ctx):
    diagnostic, confirmation = ctx.input("diagnostic"), ctx.input("confirmation")
    if diagnostic["initial_position_um"] == confirmation["initial_position_um"]:
        raise ValueError("confirmation condition overlaps investigation")
    return {
        "verdict": ctx.upstream("fresh_score")["verdict"],
        "condition_sha256": digest(confirmation),
        "fresh_execution": True,
        "physical_confirmation": False,
    }


def review(ctx):
    decisions = [ctx.upstream("score")["verdict"], ctx.upstream("confirm")["verdict"]]
    return {
        "software_decision": (
            "unresolved"
            if "unresolved" in decisions
            else "reject"
            if "rejected" in decisions
            else "adopt"
        ),
        "deployment_decision": "unresolved",
    }


HANDLERS = {
    "reference": reference,
    "observe": observe,
    "score": score,
    "fresh_observe": fresh_observe,
    "fresh_score": fresh_score,
    "confirm": confirm,
    "review": review,
}
