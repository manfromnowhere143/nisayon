"""Replay measured admission schedules from reset. Never inject the future sensor stream."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from time import monotonic_ns, process_time_ns

from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import digest, file_digest, write_json

from ..ricci_timing.contract import PERIOD, decision, job_key, startup
from ..ricci_timing.loss import history
from .audit import Study
from .driver import job
from .port import encoder, prepare, sample
from .protocol import COUNT, HERE


def reconstruct(record, plan):
    from examples.qualification.contact_transition.native import bindings

    from ..ricci_service.native import plant_for
    from ..ricci_timing.plant import check_assets
    from ..ricci_warning.runtime import Instrument

    same(bindings(), plan["native"], "different runtime")
    same(version("piqp"), plan["piqp"], "different native solver")
    check_assets()
    spec = record["spec"]
    epoch = digest(spec)
    expected = {d["tick"]: times["qp"] for d, times, _ in record["jobs"]}
    engine = Instrument(epoch, "A", spec, expected=expected)
    last = engine.controller.initial
    same(last, record["initial"], "initial command")
    plant = plant_for(spec, last)
    pending = startup(last)
    streak = 0
    end = None
    logs = iter(record["jobs"])
    stamps = []
    for j, r in enumerate(record["events"]):
        require(end is None, "motion past end")
        plant.latch(pending)
        same(digest(pending), r["applied"], "different latch")
        obs = plant.observation(j)
        same(digest(obs), r["sensor"], "regenerated observation differs")
        velocity = encoder(obs, j)
        same(velocity, r["velocity"], "different encoder values")
        if obs is None:
            stamps.append(None)
        else:
            s = sample(obs)
            stamps.append(asdict(s))
        fallback = prepare(last, velocity)
        same(digest(startup(fallback)), r["stored"]["backup"]["sha"], "different backup")
        target = record["origin"] + j * PERIOD
        request = job(
            dict(epoch=epoch, tick=j, target=target, last=last, repeats=streak, observation=obs)
        )
        same(job_key(request), r["key"], "unrelated worker job")
        proposed = None
        if r["job"] is not None:
            diag, times, feedback = next(logs)
            computed = engine.compute(request)
            reply = r["job"]["reply"]
            same(computed, {key: reply[key] for key in computed}, "worker result")
            same(engine.times["warning"], times["warning"], "observer")
            same(engine.resolve(reply, feedback, times["receipt"]), diag, "numerics or feedback")
            if computed["accept"]:
                stamp = r["stored"]["worker"]
                same(digest(decision(computed, fallback)), stamp["sha"], "worker slot")
                if not stamp["after_close"] and stamp["published"] <= target + PERIOD:
                    proposed = computed
        motion = plant.advance(j)
        same(motion, {key: r[key] for key in motion}, "different drive or physics")
        pending = decision(proposed, fallback)
        same(pending, r["issued"], "wrong continuation")
        if pending["accept"]:
            last, streak = pending["torque"], 0
        else:
            streak += 1
        end = plant.end(streak)
    require(end is not None and next(logs, None) is None, "incomplete replay")
    trace = plant.trace(spec, end, record["trace"]["cost"])
    same(trace, record["trace"], "different trajectory")
    same(assess(trace, spec), record["measured"], "task evaluation changed")
    return digest(stamps)


def one(task):
    study, i = task
    cpu = process_time_ns()
    record = study.load(i)
    samples = reconstruct(record, study.plan)
    rows = record["events"]
    return dict(
        trial=i,
        packet=study.records[i]["packet"],
        samples=samples,
        ticks=len(rows),
        history=digest(history(rows)),
        outcome=record["measured"]["outcome"],
    ), process_time_ns() - cpu


def witnesses():
    return {name: file_digest(HERE / name) for name in ("replay.py", "audit.py")}


def run(folder, index, out):
    t = monotonic_ns()
    study = Study.open(folder, index)
    results = []
    cpu = 0
    with ProcessPoolExecutor(max_workers=3) as pool:
        for item, ns in pool.map(one, ((study, i) for i in range(COUNT))):
            print(item["trial"], item["outcome"], item["ticks"], flush=True)
            results.append(item)
            cpu += ns
    write_json(
        out,
        dict(
            index=index,
            sources=witnesses(),
            trials=results,
            task_cpu_ns=cpu,
            wall_ns=monotonic_ns() - t,
        ),
    )
    print(file_digest(out))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("index")
    p.add_argument("out", type=Path)
    args = p.parse_args()
    run(args.folder, args.index, args.out)
