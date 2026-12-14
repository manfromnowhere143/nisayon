"""Collect frozen Lift panels from source. The installed review imports no producer."""

import argparse
import copy
import json
import random
import time
import uuid
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path

from nisayon.engine import conditions, declarations, reading_policy
from nisayon.engine import lift_panels as lp
from nisayon.engine.action_regions import ThresholdSender
from nisayon.engine.assets import POLICY_NAME, POLICY_SHA256
from nisayon.engine.io import digest, file_digest, write_json
from nisayon.engine.lift_regions import _context

from .native import DESIGN, ROOT, _episode, _identity, _stamp, _write
from .run import archive, inputs
from .transfer import NAMESPACE

HERE = DESIGN.parent.parent / "lift-sender-2026-12-14"


def _adaptive(executor, seed, rule, factory=ThresholdSender, fixed_threshold=None):
    """Choose inside the control loop, before applying the first command."""
    from nisayon.engine.lift import candidate, execute_action, np, robosuite, torch

    start = time.perf_counter_ns()
    np.random.seed(seed)
    torch.manual_seed(seed)
    random.seed(seed)
    env = robosuite.make(
        executor.checkpoint["env_metadata"]["env_name"],
        **copy.deepcopy(executor.environment_kwargs),
    )
    try:
        executor.policy.start_episode()
        ob = env.reset()
        table = float(env.model.mujoco_arena.table_offset[2])
        if table != 0.8 or env.control_freq != 20 or float(env.sim.data.time) != 0.0:
            raise ValueError("unexpected native reset, rate or table")
        initial = _stamp(executor, env, ob)
        gate = None
        rows = []
        reset_ns = time.perf_counter_ns() - start
        for _ in range(60):
            intention = executor.policy(ob=executor.policy_observation(ob))
            proposal = execute_action(intention, candidate("reference")).tolist()
            if gate is None:
                threshold = (
                    fixed_threshold if rule is None else lp.MENU[rule.choose(Fraction(proposal[0]))]
                )
                gate = factory(threshold)
            sent, issued = gate.step(proposal)
            ob, _, _, _ = env.step(np.asarray(issued, dtype=np.float64))
            height = float(env.sim.data.body_xpos[env.cube_body_id][2])
            rows.append(
                [
                    proposal,
                    issued,
                    sent,
                    height,
                    float(env.sim.data.time),
                    _stamp(executor, env, ob),
                ]
            )
            if bool(env._check_success()) != (height > table + 0.04):
                raise ValueError("native task mismatch")
            if height > table + 0.04:
                break
        return dict(reset=initial, rows=rows, reset_ns=reset_ns, threshold=threshold)
    finally:
        env.close()


def teacher(panel):
    if panel == "A":
        return lp.PRIOR, {"published": lp.PUBLISHED}
    pin = file_digest(HERE / "A.nisayon.zip")
    report, table, _ = lp.training(HERE, pin)
    if not report["prospective"]:
        raise ValueError("expected an originally assigned training panel")
    return pin, lp.fit(table)


def fixed(panel, context):
    parent, rules = teacher(panel)
    if file_digest(HERE / "DESIGN.md") != lp.PLAN or file_digest(ROOT / "uv.lock") != lp.LOCK:
        raise ValueError("design or lock changed")
    arms = lp.schedules(rules)
    return {
        "schema": "nisayon.development.frozen-suite.v1",
        "id": "lift-sender-" + panel,
        "condition_seeds": {"transfer": lp.seeds(panel)},
        "asset": {"sha256": POLICY_SHA256},
        "primary_sha256": parent,
        "protocol_sha256": lp.PLAN,
        "writer_sha256": file_digest(Path(__file__)),
        "policy_code": file_digest(Path(reading_policy.__file__)),
        "review_code": file_digest(Path(lp.__file__)),
        "arms": arms,
        "order": list(arms),
        "original_context": context,
    }, rules


def enrollment(panel):
    return HERE / panel / "frozen-suite.json"


def enroll(panel, folder, context):
    FROZEN = enrollment(panel)
    SEEDS = lp.seeds(panel)
    if FROZEN.exists():
        raise ValueError("conditions already committed. Use repeat on an existing study")
    folder.mkdir(parents=True)
    plan, _ = fixed(panel, context)
    if panel == "B" and json.loads(enrollment("A").read_bytes())["original_context"] != context:
        raise ValueError("panel B must retain panel A runtime")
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


def execute(panel, folder, assets, repeating, lock=None):
    if panel == "B" and not repeating:
        from .locked import verify

        verify(lock)
    FROZEN = enrollment(panel)
    SEEDS = lp.seeds(panel)
    frozen = json.loads(FROZEN.read_bytes())
    plan, rules = fixed(panel, frozen["original_context"])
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
    collect(folder, assets, FROZEN, frozen, rules, repeating)


def collect(folder, assets, FROZEN, frozen, rules, repeating, *, budget=None):
    SEEDS = frozen["condition_seeds"]["transfer"]
    ARMS = frozen["arms"]
    assignment = {
        "suite_id": frozen["id"],
        "case_id": "transfer",
        "arm": "observed_senders" if budget is None else "matched_budget",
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
            "source": {"archive": frozen["primary_sha256"], "writer": frozen["writer_sha256"]},
            "settings": {"protocol": frozen["protocol_sha256"], "order": list(ARMS)},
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
    context = _context(identity, sources=lp.INPUTS)
    _write(folder / "identity.json", identity)
    if (not repeating or budget is not None) and context != frozen["original_context"]:
        raise ValueError("native runtime or source changed")
    setup = time.perf_counter_ns() - begin
    order = 0
    for i, seed in enumerate(SEEDS):
        for j in range(len(ARMS)):
            mode = list(ARMS)[(i + j) % len(ARMS)]
            t = None if mode in rules else ARMS[mode]
            item = dict(
                process=process, seed=seed, mode=mode, threshold=t, context=context, order=order
            )
            key = f"{seed}-{mode}"
            before, pc = time.perf_counter_ns(), time.process_time_ns()
            _write(phase / (key + ".start.json"), item)
            try:
                if budget is not None:
                    data = budget(executor, seed, mode, rules.get(mode), t)
                elif mode in rules:
                    data = _adaptive(executor, seed, rules[mode])
                else:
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
        print("completed reset", i + 1, "of", len(SEEDS), flush=True)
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


def export(panel, folder, output):
    parent, rules = teacher(panel)
    files = inputs(folder)
    report, _, _ = lp.assess(files, panel, parent, rules)
    with output.open("xb") as stream:
        stream.write(archive(files, report, lp.PLAN, lp.SCHEMA))
    print(file_digest(output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("enroll", "run", "repeat", "export"))
    parser.add_argument("panel", choices=("A", "B"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--context")
    parser.add_argument("--lock-sha256")
    args = parser.parse_args()
    folder = args.folder.resolve()
    if args.stage == "enroll":
        if not args.context:
            parser.error("need preflight context")
        enroll(args.panel, folder, args.context)
    elif args.stage == "export":
        if not args.out:
            parser.error("need fresh output archive path")
        export(args.panel, folder, args.out)
    elif args.assets:
        execute(args.panel, folder, args.assets, args.stage == "repeat", args.lock_sha256)
    else:
        parser.error("need local assets")


if __name__ == "__main__":
    main()
