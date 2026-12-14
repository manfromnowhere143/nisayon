"""One fixed follow-up. A new checkout can repeat it, never relabel the conditions fresh."""

import argparse
import json
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from nisayon.engine import conditions, declarations
from nisayon.engine.assets import POLICY_NAME, POLICY_SHA256
from nisayon.engine.io import digest, file_digest, write_json
from nisayon.engine.lift_regions import review

from .native import DESIGN, ROOT, _episode, _identity, _write

PRIMARY = "f1d7a990a04b66c30b694dc5cec80ab6b0adc093cce707cc2a989246208f3770"
PROTOCOL = "18038e1b3ba04ea1252e3f82e0314d4234d2c10f497c77e2714b9c26943c653d"
HERE = DESIGN.parent
FROZEN = HERE / "frozen-suite.json"
SEEDS = list(range(220000, 220032))
ARMS = {"always": None, "alternate": None, "grid": 0.03125, "selected": 0.04645225405693054}
NAMESPACE = "panda-lift:" + POLICY_SHA256


def fixed():
    if file_digest(HERE / "TRANSFER.md") != PROTOCOL:
        raise ValueError("transfer plan changed")
    comparison = review(HERE / "lift.nisayon.zip", expected_sha256=PRIMARY)
    if (
        comparison["choice"]["first"] != ARMS["selected"]
        or comparison["first_grid_choice"]["first"] != ARMS["grid"]
    ):
        raise ValueError("chosen settings changed")
    return {
        "schema": "nisayon.development.frozen-suite.v1",
        "id": "lift-threshold-2026-12-14",
        "condition_seeds": {"transfer": SEEDS},
        "asset": {"sha256": POLICY_SHA256},
        "primary_sha256": PRIMARY,
        "protocol_sha256": PROTOCOL,
        "writer_sha256": file_digest(Path(__file__)),
        "arms": ARMS,
        "order": list(ARMS),
        "original_context": comparison["context"],
    }


def enroll(folder):
    if FROZEN.exists():
        raise ValueError("conditions already committed. Use repeat on an existing study")
    folder.mkdir(parents=True)
    plan = fixed()
    key = digest(plan)
    invocation = uuid.uuid4().hex
    assignment = conditions.reserve_fresh(ROOT, NAMESPACE, SEEDS, key, invocation)
    reservations = conditions.verify_reservation(ROOT, NAMESPACE, SEEDS, key, invocation)
    history = assignment["consumed_history"]
    frozen = {
        **plan,
        "invocation": invocation,
        "reservation_sha256": digest(reservations),
        "frozen_at": datetime.now(UTC).isoformat(),
        "previous_history_sha256": digest(history),
    }
    write_json(FROZEN, frozen)
    write_json(folder / "reservations.json", reservations)
    write_json(folder / "history.json", history)
    print(
        "reserved",
        len(SEEDS),
        "after",
        len(history["seeds"]),
        "consumed seeds",
        file_digest(FROZEN),
    )


def execute(folder, assets, repeating):
    plan = fixed()
    frozen = json.loads(FROZEN.read_bytes())
    if digest({k: frozen[k] for k in plan}) != digest(plan):
        raise ValueError("frozen study was changed")
    if repeating:
        folder.mkdir(parents=True)
    else:
        records = conditions.verify_reservation(
            ROOT, NAMESPACE, SEEDS, digest(plan), frozen["invocation"]
        )
        for key, filename in (
            ("reservation_sha256", "reservations.json"),
            ("previous_history_sha256", "history.json"),
        ):
            if digest(json.loads((folder / filename).read_bytes())) != frozen[key]:
                raise ValueError("retained reservation or history differs")
        if digest(records) != frozen["reservation_sha256"]:
            raise ValueError("reservation changed")
    assignment = {
        "suite_id": frozen["id"],
        "case_id": "transfer",
        "arm": "four_fixed_senders",
        "frozen_inputs_sha256": file_digest(FROZEN),
    }
    declaration = folder / "declaration"
    write_json(folder / "frozen.json", frozen)
    ref = declarations.declare(
        declaration,
        {
            "assignment": assignment,
            "evidence_scope": "retained_development_demonstration"
            if repeating
            else "prospective_execution",
            "candidate": {"configuration": ARMS, "configuration_sha256": digest(ARMS)},
            "source": {"archive": PRIMARY, "writer": plan["writer_sha256"]},
            "settings": {"protocol": PROTOCOL, "order": list(ARMS)},
            "evidence": [{"path": "frozen.json", "sha256": file_digest(FROZEN)}],
            "disposition": "unresolved",
            "reason": "Evaluate the fixed finite comparison. No deployment claim.",
        },
        evidence_root=folder,
    )
    start = declarations.begin_terminal(declaration, ref, evidence_root=folder)
    begin, cpu = time.perf_counter_ns(), time.process_time_ns()
    phase = folder / "transfer"
    phase.mkdir()
    process = uuid.uuid4().hex
    _write(phase / "started.json", {"phase": "transfer", "process": process})
    from nisayon.engine.lift import LiftExecutor

    executor = LiftExecutor(assets / POLICY_NAME)
    identity = _identity(executor)
    context = digest(identity)
    _write(folder / "identity.json", identity)
    if not repeating and context != frozen["original_context"]:
        raise ValueError("native runtime or source changed")
    setup = time.perf_counter_ns() - begin
    order = 0
    for i, seed in enumerate(SEEDS):
        for j in range(len(ARMS)):
            mode = list(ARMS)[(i + j) % len(ARMS)]
            t = ARMS[mode]
            item = dict(
                process=process, seed=seed, mode=mode, threshold=t, context=context, order=order
            )
            key = f"{seed}-{mode}"
            before, pc = time.perf_counter_ns(), time.process_time_ns()
            _write(phase / (key + ".start.json"), item)
            try:
                data = _episode(executor, seed, mode, t)
            except Exception as exc:
                _write(
                    phase / (key + ".error.json"),
                    {
                        "error": type(exc).__name__,
                        "wall_ns": time.perf_counter_ns() - before,
                        "cpu_ns": time.process_time_ns() - pc,
                    },
                )
                raise
            _write(
                phase / (key + ".json"),
                {
                    **item,
                    **data,
                    "wall_ns": time.perf_counter_ns() - before,
                    "cpu_ns": time.process_time_ns() - pc,
                },
            )
            order += 1
    _write(
        phase / "completed.json",
        dict(
            process=process,
            calls=order,
            wall_ns=time.perf_counter_ns() - begin,
            cpu_ns=time.process_time_ns() - cpu,
            setup_ns=setup,
        ),
    )
    references = [
        {"path": str(f.relative_to(folder)), "sha256": file_digest(f)}
        for f in [folder / "identity.json", *sorted(phase.glob("*.json"))]
    ]
    ref = declarations.finish_terminal(declaration, start, references, evidence_root=folder)
    print("completed", order, ref["sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["enroll", "acquire", "repeat"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--assets", type=Path)
    args = parser.parse_args()
    if args.phase == "enroll":
        enroll(args.folder.resolve())
    elif args.assets is None:
        parser.error("--assets is required")
    else:
        execute(args.folder.resolve(), args.assets, args.phase == "repeat")


if __name__ == "__main__":
    main()
