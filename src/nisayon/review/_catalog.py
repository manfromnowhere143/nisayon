"""The installed readers and their source-only neighbours. No packet selects code."""

import re
from collections.abc import Iterator
from typing import NamedTuple, TypedDict

from nisayon import __version__

from ._studies import STUDIES


class Route(NamedTuple):
    name: str
    key: str
    scope: str
    guide: str
    installed: bool = True
    checkpoint: bool = False
    companions: tuple[str, ...] = ()


class Entry(TypedDict):
    name: str
    scope: str
    guide: str
    command: str
    requires: str
    format: str | None
    version: str


class Capability(Entry):
    """The legacy entry plus its interface and the environment needed to use it."""

    kind: str
    access: str


KINDS = ("command", "reader", "sdk", "example", "study", "research", "web")
ACCESS = ("base", "optional", "source", "workspace", "web")


def _guide(example: str) -> str:
    return f"examples/qualification/{example}/README.md"


_PLAN = "plan_sha256"
_CAMPAIGN = "campaign_sha256"
_PROTOCOL = "protocol_sha256"
_LIFT = _guide("lift_threshold")
_PANELS = "docs/experiments/results/lift-sender-2026-12-14/README.md"
PANELS = "nisayon.lift_threshold.panels.v1"
TRAIN = Route("lift-training", _PROTOCOL, "Lift sender development panel A", _PANELS)
ROUTES = {
    "nisayon.qualification.bundle.v1": Route(
        "qualification", _PLAN, "Native software assessment", "docs/QUICKSTART.md"
    ),
    "nisayon.qualification.check_bundle.v1": Route(
        "checks",
        "model_sha256",
        "Execution and reuse of declared checks",
        _guide("executable_checks"),
    ),
    "nisayon.observed_drive.v1": Route(
        "drive",
        "contract_sha256",
        "Applied drive readings and clock uncertainty",
        _guide("g1_observation"),
    ),
    "nisayon.slider.review.v1": Route(
        "slider", _CAMPAIGN, "Simulated slider succession", _guide("succession"), checkpoint=True
    ),
    "nisayon.g1.contact.review.v1": Route(
        "contact",
        _CAMPAIGN,
        "Simulated G1 contact transition",
        _guide("contact_transition"),
        checkpoint=True,
    ),
    "nisayon.lift_threshold.v1": Route("lift-regions", _PROTOCOL, "Lift threshold regions", _LIFT),
    "nisayon.lift_threshold.observation.v1": Route(
        "lift-reading", _PROTOCOL, "Direct Lift trials and reading uncertainty", _LIFT
    ),
    "nisayon.lift_threshold.triple.v1": Route(
        "lift-conflict",
        _PROTOCOL,
        "Lift conflict across three resets",
        _LIFT,
        companions=("delay", "exclusion", "transfer"),
    ),
    PANELS: Route(
        "lift-confirmation",
        _PROTOCOL,
        "Lift sender confirmation panel B",
        _PANELS,
        companions=("A",),
    ),
    "nisayon.lift_threshold.quota.v1": Route(
        "lift-quota",
        _PROTOCOL,
        "Lift sender comparison under a shared command cap",
        _PANELS,
        companions=("A", "B"),
    ),
    **{
        f"nisayon.lift_threshold.{step}.v1": Route(
            f"lift-{step}", _PROTOCOL, f"Lift {step} study", _LIFT, installed=False
        )
        for step in ("transfer", "delay", "exclusion")
    },
    **{
        f"nisayon.g1.{kind}.v1": Route(
            f"g1-{kind}",
            _PLAN,
            f"G1 {kind.replace('_', ' ')} study",
            _guide(example),
            installed=False,
        )
        for kind, example in (
            ("station", "contact_transition"),
            ("guard", "contact_transition"),
            ("conventional", "contact_transition"),
            ("actuation", "g1_latch"),
            ("receiver", "actuator_receipt"),
            ("drive_observation", "g1_observation"),
            ("command_delivery", "command_delivery"),
        )
    },
}


def _entries() -> Iterator[Capability]:
    from nisayon.qualification.cli import parser

    entries: list[Capability] = []

    def add(
        name: str,
        scope: str,
        guide: str,
        command: str,
        requires: str = "base",
        schema: str | None = None,
        *,
        kind: str = "example",
        access: str = "base",
    ) -> None:
        entry = Capability(
            kind=kind,
            access=access,
            name=name,
            scope=scope,
            guide=guide,
            command=command,
            requires=requires,
            format=schema,
            version=__version__,
        )
        entries.append(entry)

    steps: dict[str, str] = {}
    parser(descriptions=steps)
    guides = {
        "applicability": _guide("applicability"),
        "review-checks": _guide("executable_checks"),
        "export-checks": _guide("executable_checks"),
        "review-check-bundle": _guide("executable_checks"),
        "review-check-measurements": "docs/CHECK_MEASUREMENTS.md",
        "review-native-measurement": "docs/NATIVE_MEASUREMENTS.md",
        "review-native-execution": "docs/NATIVE_EXECUTION.md",
        "native-task": "docs/NATIVE_TASK_OUTCOMES.md",
        "review-native-task": "docs/NATIVE_TASK_OUTCOMES.md",
        "summarize-check-bundle": "docs/CHECK_SUMMARY.md",
        "explain-check-bundle": "docs/CHECK_EXPLANATION.md",
        "review": "docs/PORTABLE_REVIEW.md",
        "export": "docs/PORTABLE_REVIEW.md",
        "example": "docs/QUICKSTART.md",
        "qualify": "docs/QUICKSTART.md",
    }
    runtime = {
        "review-native-execution": "matching native MuJoCo and NumPy runtime",
        "review-native-measurement": "matching native MuJoCo and NumPy runtime",
        "review-checks": "matching checker source",
        "review-check-bundle": "matching checker source",
        "review-check-measurements": "matching checker source",
        "explain-check-bundle": "matching checker source",
        "summarize-check-bundle": "matching checker source",
        "import-check-bundle": "matching checker source",
        "review-native-task": "matching checker source",
    }
    for step, purpose in steps.items():
        add(
            step,
            purpose,
            guides.get(step, "docs/NATIVE_QUALIFICATION.md"),
            f"nisayon-qualify {step} --help",
            runtime.get(step, "base"),
            kind="command",
            access="optional"
            if step in ("review-native-measurement", "review-native-execution")
            else "base",
        )
    add(
        "change-receipt",
        "Check a whole software change including investigation and confirmation",
        "docs/QUICKSTART.md",
        "nisayon review receipt.json --change --sha256 SHA256",
        "base, linked records and an independent receipt digest",
        kind="reader",
    )
    add(
        "clamp",
        "Expose a normalization error on a separate confirmation input",
        "docs/QUICKSTART.md",
        "nisayon-qualify example owner-project --clamp",
    )
    add(
        "sender-example",
        "Recompute the simulated Lift rejection under a command quota",
        _PANELS,
        "nisayon review docs/experiments/results/lift-sender-2026-12-14/quota.nisayon.zip --sha256 5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e",
        "base and matching source archives",
        access="source",
    )
    add(
        "controls",
        "Exercise synthetic evaluator controls",
        "docs/REVIEWER.md",
        "python -m nisayon.evaluation controls --json",
        kind="command",
    )
    add(
        "normalizer",
        "Run numerical reference and conventional controls",
        "docs/REVIEWER.md",
        "python -m nisayon.evaluation normalizer-controls --json",
        "records extra, Python 3.12",
        kind="command",
        access="optional",
    )
    add(
        "hold",
        "Check continuous placement error and recorder resolution with lost readings",
        "docs/reviews/hold-2026-12-15/README.md",
        "python -m nisayon.instrumentation --kind hold --help",
        kind="command",
    )
    add(
        "planar_reference",
        "Check calibration against a common reference",
        _guide("planar_reference"),
        "python -m nisayon.instrumentation --kind planar --help",
        kind="command",
    )
    add(
        "native_task_case",
        "Review retained native task measurements",
        _guide("native_task_case"),
        "nisayon-qualify native-task --help",
    )
    for example, purpose, script in (
        ("sequential_audit", "Finite inspection with interruption and recovery", "run.py"),
        ("owner_effort", "Record observed work and unknown costs", "effort.py"),
        ("pad_pilot", "Review pad installation and repeatability evidence", "review.py"),
        ("compound_change", "Test interacting changes together", "run.py"),
        ("monitoring_audit", "Check monitoring decisions and reference sensitivity", "audit.py"),
        ("scoped_checks", "Declare dependencies for executable checks", "run_example.py"),
        ("owner_reads", "Examine owner file reads", "probe.py"),
        ("openpi_images", "OpenPI image composition", "run_matrix.py"),
        ("kornia_mix", "Kornia augmentation comparison", "qualify.py"),
        ("camera_slots", "Replay the camera assignment study", "verify_evidence.py"),
    ):
        module = f"examples.qualification.{example}.{script[:-3]}"
        if example in {"pad_pilot", "camera_slots"}:
            command = f"uv run --frozen python -m {module}"
            if example == "camera_slots":
                command += " docs/experiments/results/camera-slot-qualification-2026-10-28"
        else:
            command = f"uv run --frozen python examples/qualification/{example}/{script} --help"
        add(example, purpose, _guide(example), command, "source example", access="source")

    for schema, route in [*ROUTES.items(), (PANELS, TRAIN)]:
        needs = ["base" if route.installed else "source reader"]
        command = (
            "nisayon review PACKET --sha256 SHA256"
            if route.installed
            else "nisayon review PACKET --identify"
        )
        if route.name == "checks":
            needs.append("matching checker source")
        if route.checkpoint:
            command += " --checkpoint CHECKPOINT"
        needs.extend(f"{stem}.nisayon.zip" for stem in route.companions)
        add(
            route.name,
            route.scope,
            route.guide,
            command,
            ", ".join(needs),
            schema,
            kind="reader",
            access="base" if route.installed else "source",
        )
    yield from entries
    for name, spec in STUDIES.items():
        yield Capability(
            name=f"study-{name}",
            scope=f"{spec.study} · {spec.title}",
            guide=spec.guide,
            command=f"nisayon study {name}",
            requires="included records, offline",
            format=None,
            version=__version__,
            kind="study",
            access="base",
        )
    from ._surfaces import surfaces

    yield from surfaces()


def catalog(
    query: str = "", *, kind: str | None = None, access: str | None = None
) -> list[Capability]:
    """Find interfaces without loading optional runtimes or reading the workspace.

    Match all words, case insensitively. Access describes where the task runs.
    Requirements describe additional inputs. A match never runs the command.
    """
    if kind is not None and kind not in KINDS:
        raise ValueError(f"Unknown interface kind {kind!r}")
    if access is not None and access not in ACCESS:
        raise ValueError(f"Unknown access filter {access!r}")
    terms = [
        re.compile(r"(?<![a-z0-9])" + re.escape(word.replace("_", "-")))
        for word in query.casefold().split()
    ]
    result: list[Capability] = []
    for row in _entries():
        if kind and row["kind"] != kind or access and row["access"] != access:
            continue
        text = " ".join(v for v in row.values() if isinstance(v, str)).casefold()
        # Accept module paths, kebab-case command names and Python identifiers.
        normalized = text.replace("_", "-")
        if all(term.search(normalized) for term in terms):
            result.append(row)
    if terms:
        # An exact command or topic comes before an incidental match in a guide.
        def priority(row: Capability) -> int:
            name = row["name"].casefold().replace("_", "-")
            if name == query.casefold().strip().replace("_", "-"):
                return 0
            primary = name + " " + row["scope"].casefold().replace("_", "-")
            if all(re.search(t.pattern + r"(?![a-z0-9])", primary) for t in terms):
                return 1
            return 2 if all(t.search(primary) for t in terms) else 3

        result.sort(key=priority)
    return result


def discover(query: str = "", *, kind: str | None = None, access: str | None = None) -> list[Entry]:
    """Seven-field projection for existing clients. Use catalog for kind and access."""
    return [
        Entry(
            name=c["name"],
            scope=c["scope"],
            guide=c["guide"],
            command=c["command"],
            requires=c["requires"],
            format=c["format"],
            version=c["version"],
        )
        for c in catalog(query, kind=kind, access=access)
    ]
