"""Bind offline numeric telemetry to the existing qualification engine.

These stateless handlers read only captured CheckContext inputs. The model review
is an exposed example, not independent approval. Confirmation means a fresh
software invocation on a second declared capture; it does not prove that capture
came from a new physical trial. Do not use it to accept a robot intervention.
"""

from pathlib import Path

from nisayon.engine.io import decode_json, file_digest, write_json
from nisayon.instrumentation.rtde import audit_rtde_csv
from nisayon.qualification import DependencyModel


def _audit(ctx, capture):
    timing = ctx.input("timing")
    if not isinstance(timing, dict) or set(timing) != {
        "period_ns",
        "tolerance_ns",
        "required_fields",
    }:
        raise ValueError("unsupported timing contract")
    if not isinstance(timing["required_fields"], list):
        raise ValueError("required_fields must be a list")
    return audit_rtde_csv(
        ctx.input_bytes(capture),
        period_ns=timing["period_ns"],
        tolerance_ns=timing["tolerance_ns"],
        required_fields=tuple(timing["required_fields"]),
    )


def observe(ctx):
    return _audit(ctx, "capture")


def confirm(ctx):
    return _audit(ctx, "confirmation_capture")


def review(ctx):
    if ctx.input("scoring") != {
        "required_status": "within_declared_interval",
        "distinct_capture_bytes": True,
    }:
        raise ValueError("unsupported software scoring contract")
    rows = [ctx.upstream("observe"), ctx.upstream("confirm")]
    distinct = rows[0]["raw_sha256"] != rows[1]["raw_sha256"]
    valid = all(row["status"] == "within_declared_interval" for row in rows)
    return {
        "software_interval_contract": "supported" if distinct and valid else "unresolved",
        "distinct_capture_bytes": distinct,
        "capture_completeness": "unresolved",
        "physical_decision": "unresolved",
        "scope": "Offline interval checks; distinct bytes do not establish independent physical trials",
    }


HANDLERS = {"observe": observe, "confirm": confirm, "review": review}


def implementation_files() -> list[Path]:
    import nisayon.instrumentation.clocks as clocks
    import nisayon.instrumentation.rtde as rtde

    # The SDK automatically binds handler files and its own implementation.
    return [Path(rtde.__file__), Path(clocks.__file__)]


def model_at(root: Path) -> DependencyModel:
    """Create a local, explicitly self-reviewed example dependency declaration."""
    kinds = {
        "capture": "data",
        "confirmation_capture": "data",
        "timing": "protocol",
        "scoring": "scoring",
        "runtime": "runtime",
        "population": "population",
        "procedure": "code",
    }
    common = ["timing", "runtime", "population", "procedure"]
    declaration = {
        "schema": "nisayon.qualification.dependencies.v1",
        "id": "offline-rtde-intervals-v1",
        "scope": "Exposed software capture audit; physical confirmation and completeness unresolved",
        "inputs": {key: {"kind": kind, "description": key} for key, kind in kinds.items()},
        "checks": {
            "observe": {
                "kind": "observation",
                "depends_on": ["capture", *common],
                "refresh": "on_change",
            },
            "confirm": {
                "kind": "confirmation",
                "depends_on": ["confirmation_capture", *common],
                "refresh": "always",
            },
            "review": {
                "kind": "review",
                "depends_on": ["observe", "confirm", "scoring"],
                "refresh": "on_change",
            },
        },
        "decisions": {
            "intervals": {
                "depends_on": ["review"],
                "description": "Declared software interval contract only",
            }
        },
        "review": None,
    }
    model = DependencyModel.from_dict(declaration)
    record = {
        "schema": "nisayon.qualification.dependency_review.v1",
        "definition_sha256": model.definition_sha256,
        "reviewer": "exposed development example",
        "coverage": "reviewed_for_declared_scope",
        "statement": "Self-reviewed frozen stateless capture handlers; arbitrary I/O and physical validity outside scope. Not independent approval.",
    }
    path = root / "model-review.json"
    if not path.exists():
        write_json(path, record)
    elif decode_json(path.read_bytes()) != record:
        raise ValueError("Existing review differs; use a new evidence root")
    declaration["review"] = {
        "definition_sha256": model.definition_sha256,
        "reviewer": record["reviewer"],
        "artifact": {"path": path.name, "sha256": file_digest(path)},
    }
    return DependencyModel.from_dict(declaration)
