"""Read one source-bound simulated service. A counterfactual verdict never replaces history."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest

from ..ricci_state.protocol import FEEDBACK, disposition
from ..ricci_timing.contract import PERIOD, backup, startup
from .eligibility import MAX_AGE_NS, SHADOW, Candidate, Window, qualify_backup, qualify_proposal
from .pins import INDEX
from .records import ARCHIVES, HERE, load

STUDIES = {**ARCHIVES, "N126": (HERE / "evidence/measured", INDEX)}


def _assets(plan):
    root = HERE.parent / "ricci_brain01"
    files = [
        *(root / "ricci_brain").glob("*.py"),
        *(
            root / name
            for name in (
                "protocol.json",
                "reference.json",
                "uv.lock",
                "pyproject.toml",
                "campaign.json",
            )
        ),
    ]
    source = {p.name: file_digest(p) for p in files}
    same(digest(source), plan["native"]["brain"], "unrecognized Brain 01 inputs")
    return source


SOLVERS = {"A": "osqp", "B": "osqp_continue", "C": "osqp_selective_piqp", "D": "piqp"}
MEMORY = {"A": "retain", "B": "retain_feedback", "C": "restore", "D": "clear", "E": "cold"}


@dataclass(frozen=True, slots=True)
class Identity:
    study: str
    trial: int
    index: str
    packet: str
    plan: str
    epoch: str
    seed: int
    mass_g: int
    recipe: tuple[tuple[str, int], ...]
    initial_state: str
    controller: str
    assets: str
    transducers: str
    plant: str
    clock_contract: str
    hold_jobs: tuple[int, ...]
    delayed_replies: tuple[int, ...]
    pressure_jobs: tuple[int, ...]
    trace_backup: bool
    native: str
    sources: str
    evaluator: str
    solver: str
    feedback: str
    memory: str
    rule: str
    action: str
    origin_ns: int
    sensor_evidence: str
    shadow: str = SHADOW
    max_input_age_ns: int = MAX_AGE_NS
    period_ns: int = PERIOD
    sensor_period_ns: int = 2_000_000
    sim_origin_ns: int = 0
    application_delay_ticks: int = 1


@dataclass(frozen=True, slots=True)
class Sensor:
    sha256: str
    tick: int | None
    acquired_s: float | None
    delivered_s: float | None
    valid: tuple[bool, ...] | None
    capture_substep: int | None
    age_at_release_ns: int | None


@dataclass(frozen=True, slots=True)
class Job:
    key: str
    sent_ns: int
    begin_ns: int
    checkpoint_ns: int
    entry_ns: int
    returned_ns: int
    cpu_ns: int
    result_sent_ns: int
    received_ns: int
    validated_ns: int
    ack_begin_ns: int
    ack_generated_ns: int
    ack_received_ns: int
    ack_checked_ns: int
    treated_ns: int
    free_ns: int
    available_ns: int
    accepted: bool
    vetoes: tuple[str, ...]
    worker_torque_nm: tuple[float, ...]
    release_fixture: bool
    disposition: str
    estimate: str
    primal_before: str | None
    primal_candidate: str | None
    primal_after: str | None
    iterations: int | None
    solver_status: str
    absolute_residual: float | None
    normalized_residual: float | None
    dynamics_residual: float | None
    solver_entry_ns: int | None
    warning: tuple[int | None, ...] | None


@dataclass(frozen=True, slots=True)
class Interval:
    tick: int
    sim_release_ns: int
    target_ns: int
    edge_ns: int
    woke_ns: int
    latched_ns: int
    prepared_ns: int
    taken_ns: int | None
    integrated_ns: int
    selected_ns: int
    sensor: Sensor
    dispatch: Literal["driver", "expired", "started"]
    job: Job | None
    proposal: Candidate
    backup_window: Window
    backup: Candidate
    backup_parent: int | None
    selection: str
    issued_nm: tuple[float, ...]
    release_fixture: bool
    shadow_choice: Literal["proposal", "backup", "no_qualified_command"]
    issued_sha256: str
    applied_this_interval: str
    applied_nm: tuple[float, ...]
    applied_release_fixture: bool
    drive_this_interval: str
    physics: str
    next_latch_ns: int | None
    next_drive: str | None
    physical_actuator_measurement: None = None


@dataclass(frozen=True, slots=True)
class Service:
    identity: Identity
    rows: tuple[Interval, ...]
    outcome: str
    terminal: str
    violations: tuple[tuple[str, int], ...]
    setdown_ticks: int
    park_min_m: float | None
    inspect_max_error_m: float | None


def _job(slot, log, edge):
    diag, times, _ = log
    reply = slot["reply"]
    marks = times.get("qp", {}).get("marks", {})
    return Job(
        key=reply["key"],
        sent_ns=slot["sent"],
        begin_ns=times["begin"],
        checkpoint_ns=times["snapshot"],
        entry_ns=reply["entry"],
        returned_ns=reply["returned"],
        cpu_ns=reply["cpu"],
        result_sent_ns=reply["sent"],
        received_ns=slot["received"],
        validated_ns=slot["validated"],
        ack_begin_ns=times["generating"],
        ack_generated_ns=times["responding"],
        ack_received_ns=times["receipt"],
        ack_checked_ns=slot["ack"],
        treated_ns=times["treated"],
        free_ns=slot["free"],
        available_ns=slot["ready"],
        accepted=reply["accept"],
        vetoes=tuple(diag["reasons"]),
        worker_torque_nm=tuple(reply["torque"]),
        release_fixture=reply["release"],
        disposition=disposition(slot["validated"], edge, reply["accept"]),
        estimate=diag["estimate"],
        primal_before=diag["before"],
        primal_candidate=diag["candidate"],
        primal_after=diag["after"],
        iterations=diag["iterations"],
        solver_status=diag["status"],
        absolute_residual=diag["absolute"],
        dynamics_residual=diag["dynamics"],
        normalized_residual=diag["residual"],
        solver_entry_ns=None if "ready" not in marks else edge - PERIOD + marks["ready"],
        warning=tuple(times["warning"]) if "warning" in times else None,
    )


def _rows(record, taken, logs, samples, marks):
    jobs = iter(logs)
    last = record["initial"]
    applied = startup(last)
    parent = None
    events = record["events"]
    for j, (e, take, sample) in enumerate(zip(events, taken, samples, strict=True)):
        sim = j * PERIOD
        target = record["origin"] + sim
        edge = target + PERIOD
        slot = e["job"]
        job = None if slot is None else _job(slot, next(jobs), edge)
        dispatch = "started" if job else "driver" if take is None else "expired"
        proposed = qualify_proposal(slot, sample, sim, edge)
        lo, hi = (e["latched"], e["prepared"]) if marks is None else marks[j]
        window = Window(lo, hi, edge)
        alternative = qualify_backup(last, e["velocity"], sample, sim, window)
        historical = e["issued"]
        if not historical["accept"]:
            same(historical["torque"], backup(last, e["velocity"]), "unexplained fallback")
        shadow = (
            "proposal"
            if proposed.eligible
            else "backup"
            if alternative.eligible
            else "no_qualified_command"
        )
        sensor = (
            Sensor(e["sensor"], None, None, None, None, None, None)
            if sample is None
            else Sensor(
                e["sensor"],
                sample.tick,
                sample.acquired_s,
                sample.delivered_s,
                sample.valid,
                sample.tick % 10,
                sim - round(sample.acquired_s * 1e9),
            )
        )
        following = events[j + 1] if j + 1 < len(events) else None
        issued = digest(historical)
        same(digest(applied), e["applied"], "wrong simulated latch")
        yield Interval(
            tick=j,
            sim_release_ns=sim,
            target_ns=target,
            edge_ns=edge,
            woke_ns=e["woke"],
            latched_ns=e["latched"],
            prepared_ns=e["prepared"],
            taken_ns=take,
            integrated_ns=e["integrated"],
            selected_ns=e["selected"],
            sensor=sensor,
            dispatch=dispatch,
            job=job,
            proposal=proposed,
            backup_window=window,
            backup=alternative,
            backup_parent=parent,
            selection="proposal" if historical["accept"] else "backup",
            issued_nm=tuple(historical["torque"]),
            release_fixture=historical["release"],
            shadow_choice=shadow,
            issued_sha256=issued,
            applied_this_interval=e["applied"],
            applied_nm=tuple(applied["torque"]),
            applied_release_fixture=applied["release"],
            drive_this_interval=e["drive"],
            physics=e["physics"],
            next_latch_ns=following["latched"] if following else None,
            next_drive=following["drive"] if following else None,
        )
        applied = historical
        if historical["accept"]:
            parent, last = j, historical["torque"]


def read(
    study: str, trial: int, *, sensors: Literal["archive", "replay", "attested"] = "archive"
) -> Service:
    """Archive mode never promotes a sensor digest to a channel-validity claim."""
    require(type(study) is str and study in STUDIES, "unknown study")
    return _read(study, trial, *STUDIES[study], sensors)


def read_acquisition(
    folder: str | Path,
    trial: int,
    *,
    index_sha256: str,
    sensors: Literal["archive", "replay"] = "archive",
) -> Service:
    """Check one trial in a separately completed N126 study using its own index pin."""
    require(sensors in ("archive", "replay"), "no published attestation for a separate acquisition")
    return _read("N126", trial, Path(folder), index_sha256, sensors)


def _read(study, trial, folder, index, sensors):
    spec, packet, result, sha, plan = load(study, trial, folder, index)
    record = packet["record"]
    if sensors == "replay":
        from .native import reconstruct

        samples = reconstruct(study, spec, packet, result, plan)
    elif sensors == "archive":
        samples = [None] * len(record["events"])
    elif sensors == "attested":
        from .attestation import recover

        samples = recover(study, trial, sha, result)
    else:
        raise ValueError("unknown sensor evidence")
    assets = _assets(plan)
    identity = Identity(
        study=study,
        trial=trial,
        index=index,
        packet=sha,
        plan=spec["plan"],
        epoch=digest(spec),
        seed=spec["condition"]["seed"],
        mass_g=spec["condition"]["mass_g"],
        recipe=tuple(sorted(spec["recipe"].items())),
        initial_state=record["trace"]["hashes"]["initial"],
        controller=plan["native"]["brain"],
        assets=assets["reference.json"],
        transducers=assets["sensing.py"],
        plant=plan["sources"]["plant.py"],
        clock_contract=plan["sources"]["contract.py"],
        hold_jobs=tuple(spec["holds"]),
        delayed_replies=tuple(spec.get("delay", ())),
        pressure_jobs=tuple(spec.get("pressure", ())),
        trace_backup=spec.get("instrument_backup", False),
        native=digest(plan["native"]),
        sources=digest(plan["sources"]),
        evaluator=plan["sources"]["src/nisayon/engine/contact_rules.py"],
        solver=SOLVERS[spec.get("policy", "A")],
        feedback="disposition" if spec["arm"] in FEEDBACK else "digest",
        memory=MEMORY[spec["arm"]],
        rule=spec.get("rule", "original"),
        action=spec.get("action", "none"),
        origin_ns=record["origin"],
        sensor_evidence=sensors,
    )
    rows = tuple(
        _rows(record, packet["taken"], packet["jobs"], samples, packet.get("backup_bounds"))
    )
    return Service(
        identity,
        rows,
        result["outcome"],
        record["trace"]["end"],
        tuple(sorted(result["violations"].items())),
        result["setdown_ticks"],
        result["park_min_m"],
        result["inspect_max_error_m"],
    )


def differences(left: Service, right: Service) -> dict[str, int | None]:
    """First difference by event type over the common prefix. No causal attribution."""

    def features(row):
        job = row.job
        return {
            "sensor": row.sensor.sha256,
            "dispatch": row.dispatch,
            "estimate": job.estimate if job else None,
            "primal": (job.primal_before, job.primal_candidate, job.primal_after) if job else None,
            "worker": (job.worker_torque_nm, job.release_fixture, job.vetoes) if job else None,
            "disposition": job.disposition if job else None,
            "backup_readiness": row.backup_window.status,
            "selected": row.issued_sha256,
            "applied": row.applied_this_interval,
            "drive": row.drive_this_interval,
            "physics": row.physics,
        }

    diff = dict.fromkeys(features(left.rows[0]))
    for a, b in zip(left.rows, right.rows, strict=False):
        r = features(b)
        for key, value in features(a).items():
            if diff[key] is None and value != r[key]:
                diff[key] = a.tick
    diff["length"] = (
        min(len(left.rows), len(right.rows)) if len(left.rows) != len(right.rows) else None
    )
    return diff
