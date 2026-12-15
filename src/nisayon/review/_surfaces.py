"""Reviewed discovery metadata. Never import a plugin or execute a study to list it."""

import json
from collections.abc import Iterator
from importlib.resources import files

from nisayon import __version__

from ._catalog import Capability

_GUIDE = "docs/CAPABILITIES.md"
_LAB = "docs/LABORATORY.txt"
_EVAL = "docs/evaluation/README.md"
_OWNER = "docs/NATIVE_QUALIFICATION.md"
_DEV = "docs/DEVELOPMENT.md"

# Group related Python names under the guide that explains their actual contract.
# Tests compare these groups with the packages' __all__ on each change.
_PYTHON = {
    "qualification": (
        (
            "Plan and inspect owner software",
            _OWNER,
            "Assessment CaseSpec ExperimentPlan ExecutionContext RunEvidence assess_change "
            "assess_reuse evidence_at inspect_run plan_change run_plan",
        ),
        (
            "Investigation and independent confirmation",
            "docs/QUICKSTART.md",
            "qualify_change inspect_change",
        ),
        (
            "Review portable evidence",
            "docs/PORTABLE_REVIEW.md",
            "export_run inspect_bundle export_checks import_check_bundle inspect_check_bundle",
        ),
        (
            "Dependencies and reuse",
            "examples/qualification/applicability/README.md",
            "DependencyModel EvidenceState plan_applicability record_check",
        ),
        (
            "Declare, run and inspect checks",
            "examples/qualification/executable_checks/README.md",
            "CheckContext CheckImplementation execute_checks inspect_checks",
        ),
        ("Reconstruct the attempt history", "docs/CHECK_EXPLANATION.md", "explain_check_bundle"),
        ("Project recorded check results", "docs/CHECK_SUMMARY.md", "summarize_check_bundle"),
        (
            "Measurement contract and reassessment",
            "docs/CHECK_MEASUREMENTS.md",
            "MeasurementContract assess_measurements reassess_check_measurements",
        ),
        (
            "Monitoring and reference sensitivity",
            "examples/qualification/monitoring_audit/README.md",
            "summarize_monitoring assess_monitoring_audit assess_reference_sensitivity "
            "freeze_monitoring_audit monitoring_audit_panel",
        ),
        (
            "Native paired tasks",
            "docs/NATIVE_TASK_OUTCOMES.md",
            "NativeTaskProtocol assess_native_task run_native_task reassess_native_task_bundle task_measurement_contract",
        ),
        (
            "Native measurements",
            "docs/NATIVE_MEASUREMENTS.md",
            "MujocoOnRecorder capture_libero_success reassess_native_measurements",
        ),
        (
            "Native execution",
            "docs/NATIVE_EXECUTION.md",
            "execute_libero_window reassess_native_execution",
        ),
    ),
    "review": (
        ("Discover commands and Python interfaces", _GUIDE, "Entry Capability discover catalog"),
        ("Recompute bundled study results", _GUIDE, "StudyReport study"),
        (
            "Identify and review a pinned packet",
            "docs/QUICKSTART.md",
            "Identity Report ChangeReport ReviewError identify review review_change",
        ),
    ),
    "lab": (
        (
            "Contact dynamics instrument",
            _LAB,
            "capabilities execute experiment inspect_packet validate_parameters",
        ),
    ),
    "evaluation": (
        (
            "Evaluate recorded and synthetic cases",
            _EVAL,
            "PROTOCOL_ID SCENARIOS Malformed canonical_json digest_of evaluate_bundle evaluate_first_case "
            "evaluate_loaded positive_bundle replay_control run_controls write_bundle write_scenario",
        ),
    ),
    "instrumentation": (
        (
            "Continuous placement and missing readings",
            "docs/reviews/hold-2026-12-15/README.md",
            "hold.audit_hold hold.verify_hold",
        ),
        (
            "Planar translation and calibration",
            "examples/qualification/planar_reference/README.md",
            "planar.audit_planar planar.verify_planar",
        ),
        (
            "Device clock and physical measurement",
            "docs/engineering/PHYSICAL_INTERFACES.md",
            "clocks.Marker clocks.ClockFit clocks.fit_clock measurement.BoundedObservation "
            "measurement.compare_upper_bound rtde.audit_rtde_csv",
        ),
        (
            "Repeatability of measured placements",
            "docs/engineering/MEASUREMENT_REPEATABILITY.md",
            "repeatability.audit_repeatability",
        ),
        (
            "G1 drive observations",
            "examples/qualification/g1_observation/README.md",
            "drive.assess drive.review_packet drive.export",
        ),
    ),
}

_EVALUATION = {
    "evaluate": "Decide a recorded evaluation bundle",
    "fixtures": "Write synthetic development bundles",
    "replay-control": "Derive an invalid replay control",
    "score": "Score a comparison ledger",
    "prospective": "Check prospective declarations against terminal references",
    "temporal": "Assess asynchronous action chunks and resets",
    "external": "N114 N117 check measurement coverage and paired reset continuity",
    "inventory-robolab": "Inventory a RoboLab HDF5 recording",
    "processor": "Assess a processor observation",
    "processor-store": "Check an external decision store",
    "processor-controls": "Exercise synthetic processor checks",
    "population": "Assess population membership and identity",
    "population-conventional": "Run the conventional population diagnostic",
    "population-controls": "Compare population controls",
    "normalizer": "Evaluate normalization statistics",
    "normalizer-conventional": "Run the conventional normalizer",
    "normalizer-coverage": "Check normalizer inventory coverage",
    "normalizer-store": "Assess a retained normalizer store",
    "a1-assess": "Assess the A1 pilot",
    "a1-runtime-assess": "Assess the A1 runtime",
    "ledger": "Measure evaluator cost",
    "reserved": "Manifest checks for an authorized evaluator only",
    "package": "Check a screen package in its source environment",
    "index": "Index the evaluator evidence",
    "scenarios": "List synthetic controls",
}


def _row(
    name: str,
    purpose: str,
    guide: str,
    command: str,
    *,
    kind: str = "command",
    access: str = "base",
    requires: str = "base",
) -> Capability:
    return Capability(
        name=name,
        scope=purpose,
        guide=guide,
        command=command,
        requires=requires,
        format=None,
        version=__version__,
        kind=kind,
        access=access,
    )


def _sdk() -> Iterator[Capability]:
    for package, groups in _PYTHON.items():
        for purpose, guide, names in groups:
            for name in names.split():
                symbol = f"nisayon.{package}.{name}"
                native = (
                    guide in {"docs/NATIVE_EXECUTION.md", "docs/NATIVE_MEASUREMENTS.md"}
                    or symbol == "nisayon.lab.execute"
                )
                yield _row(
                    symbol,
                    purpose,
                    guide,
                    f"python -m pydoc {symbol}",
                    kind="sdk",
                    access="optional" if native else "base",
                    requires="matching native environment for execution" if native else "base",
                )


_ENGINE = {
    "comparison_recovery": "Inspect interrupted comparisons",
    "confirmation_view": "Export a retained confirmation for inspection",
    "contact_review": "Review paired Ricci G1 contact changes",
    "development": "Reproduce assigned development incidents",
    "family_calibration": "Calibrate timing and reset probes",
    "first_case": "Run the first development case",
    "integrate": "Bind execution to external evaluation",
    "joint_case": "Reproduce the frozen Lift case",
    "lift_budget": "Check the Lift command quota",
    "lift_conflict": "Check a three-reset conflict",
    "lift_panels": "Review sender confirmation panels",
    "lift_regions": "Review Lift command regions",
    "qualify_development": "Check known diagnostic paths",
    "recovery": "Inspect partial assignments",
    "retained_declarations": "Order declarations on retained records",
    "robolab_record": "Read the pinned RoboLab demonstration",
    "screen": "Screen packaging · evaluator access restrictions apply",
    "temporal_experiment": "Inspect the temporal software comparison",
    "temporal_source": "Check a pinned LeRobot lifecycle",
}


def _engine() -> Iterator[Capability]:
    for module, title in _ENGINE.items():
        guide = {
            "contact_review": "examples/qualification/contact_transition/README.md",
            "robolab_record": "docs/experiments/ROBOLAB_RECORD.md",
            "lift_budget": "docs/experiments/results/lift-sender-2026-12-14/README.md",
            "lift_panels": "docs/experiments/results/lift-sender-2026-12-14/README.md",
            "lift_regions": "examples/qualification/lift_threshold/README.md",
            "lift_conflict": "examples/qualification/lift_threshold/README.md",
            "temporal_source": "docs/experiments/TEMPORAL_INTERFACE.md",
            "temporal_experiment": "docs/experiments/TEMPORAL_INTERFACE.md",
        }.get(module, _GUIDE)
        yield _row(
            "engine-" + module.replace("_", "-"),
            title,
            guide,
            f"python -m nisayon.engine.{module} --help",
            access="source",
            requires="research command, matching study files and runtime",
        )
    for module, guide, purpose in (
        ("contribution_memory", "docs/CONTRIBUTION_MEMORY.md", "Inspect contribution history"),
        ("engagement_agent", "docs/ENGAGEMENTS.md", "Inspect investigation options"),
    ):
        yield _row(
            module.replace("_", "-"),
            purpose,
            guide,
            f"python -m nisayon.{module} --help",
            access="workspace",
            requires="Nisayon workspace",
        )
    yield _row(
        "decision-review",
        "N113 assess an external record and a two-stage decision",
        "examples/qualification/decision_review/README.md",
        "nisayon review --help",
        kind="example",
        access="source",
        requires="matching source examples",
    )


def _commands() -> Iterator[Capability]:
    yield _row(
        "doctor",
        "Check installed distribution and dependency versions",
        _DEV,
        "nisayon doctor --installed --json",
    )
    yield _row(
        "qualify-change",
        "Run owner qualification through the top-level CLI",
        _OWNER,
        "nisayon qualify --help",
    )
    yield _row("discover", "Search the installed SDK and CLI", _GUIDE, "nisayon discover --help")
    yield _row(
        "identify",
        "Identify packet transport without reassessment",
        _GUIDE,
        "nisayon review PACKET --identify",
    )
    yield _row(
        "lift-transfer-check",
        "Verify retained Panda Lift B2 transfer records",
        _DEV,
        "nisayon verify-lift-transfer --help",
    )
    yield _row(
        "processor-inspect",
        "Read a retained processor store",
        _DEV,
        "nisayon external-decision inspect --help",
    )
    for verb, purpose in (
        ("capabilities", "List local contact dynamics capabilities"),
        ("validate", "Validate a contact experiment"),
        ("run", "Execute four contact dynamics simulations"),
        ("inspect", "Check a retained contact packet"),
        ("serve", "Serve the loopback workbench"),
    ):
        native = verb == "run"
        yield _row(
            f"lab-{verb}",
            purpose,
            _LAB,
            f"python -m nisayon.lab {verb}" + ("" if verb == "capabilities" else " --help"),
            access="optional" if native else "base",
            requires="locked native profile" if native else "base",
        )
    for name, description in _EVALUATION.items():
        guide = {
            "temporal": "docs/experiments/TEMPORAL_INTERFACE.md",
            "external": "docs/reviews/paired-states-2026-12-15/README.md",
            "inventory-robolab": "docs/evaluation/EXTERNAL_RECORD_ROBOLAB.md",
        }.get(name, _EVAL)
        optional = name.startswith(("normalizer", "a1-", "population", "inventory-"))
        if name.startswith(("normalizer", "population", "processor")):
            guide = f"docs/evaluation/{name.split('-')[0].upper()}_REFERENCE.md"
        local = name in {"package", "reserved"}
        yield _row(
            f"evaluation-{name}",
            description,
            guide,
            f"python -m nisayon.evaluation {name} --help",
            requires="matching evaluator checkout"
            if local
            else "records profile"
            if optional
            else "base",
            access="source" if local else "optional" if optional else "base",
        )
    for name, guide, purpose in (
        (
            "rtde",
            "docs/engineering/PHYSICAL_INTERFACES.md",
            "UR telemetry fields and sample timing",
        ),
        (
            "repeatability",
            "docs/engineering/MEASUREMENT_REPEATABILITY.md",
            "Repeated measurement uncertainty",
        ),
    ):
        yield _row(name, purpose, guide, f"python -m nisayon.instrumentation --kind {name} --help")
    for verb in ("example", "review", "inspect"):
        yield _row(
            f"drive-{verb}",
            f"G1 drive capture · {verb}",
            "examples/qualification/g1_observation/README.md",
            f"python -m nisayon.instrumentation.drive {verb} --help",
        )
    for verb in ("verify", "mutate", "replicate", "record"):
        yield _row(
            f"verification-{verb}",
            f"N115 fixed weight development certificate · {verb}",
            "docs/reviews/verification-2026-12-15/README.md",
            f"python -m nisayon.verification {verb} --help",
            access="source",
            requires="matching development files and numerical profile",
        )
    for name in (
        "start",
        "status",
        "map",
        "search",
        "read",
        "memory add",
        "memory search",
        "checkpoint",
        "checkpoints",
        "engagements scan",
        "engagements status",
        "engagements review",
        "run",
        "runs",
        "external-decision run",
    ):
        yield _row(
            "workspace-" + name.replace(" ", "-"),
            "Workspace · " + name,
            "docs/ENGAGEMENTS.md" if name.startswith("engagements") else _DEV,
            f"nisayon {name} --help",
            access="workspace",
            requires="Nisayon workspace",
        )
    yield _row(
        "mcp",
        "MCP workspace tools",
        _DEV,
        "nisayon-mcp",
        access="workspace",
        requires="Nisayon workspace and MCP client",
    )


def _sources() -> Iterator[Capability]:
    # The snapshot is curated from a public Git commit. No local tree scan.
    reports = json.loads(files(__package__).joinpath("reports.json").read_bytes())
    for guide, title in reports["guides"].items():
        parts = guide.split("/")
        category = parts[1] if parts[0] == "docs" and len(parts) > 2 else "source"
        slug = parts[-2] if parts[-1] == "README.md" else parts[-1].removesuffix(".md").lower()
        yield _row(
            f"{category}-{slug.replace('_', '-')}",
            title,
            guide,
            f"https://github.com/manfromnowhere143/nisayon/blob/{reports['revision']}/{guide}",
            kind="research",
            access="source",
            requires="public report, see its reproduction instructions",
        )
    for view, purpose in (
        (
            "thing",
            "Thing · a pair of mobile robotic hands, single hand, assembly and support studies",
        ),
        ("concepts", "Ricci Brain · interactive assembly, motion and recorded simulation"),
        ("lab", "Panda laboratory · inspect recorded commands and contact dynamics"),
    ):
        yield _row(
            "web-" + view,
            purpose,
            _GUIDE,
            f"https://nisayon.danielwahnich.dev/#view={view}",
            kind="web",
            access="web",
            requires="browser, online for first visit",
        )


def surfaces() -> Iterator[Capability]:
    yield from _commands()
    yield from _engine()
    yield from _sdk()
    yield from _sources()
