"""Intervene on the memory carried by two discarded jobs. No wall clock is resampled."""

import argparse
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from time import monotonic_ns as now

from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from ..ricci_timing.contract import PERIOD
from ..ricci_timing.loss import compare, history
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import assignment, engine
from .protocol import HERE, bindings

MODES = ("none", "warm", "other", "all")
CASES = tuple(product(MODES, repeat=2))


def identity():
    from .pins import INDEX

    return {
        "index": INDEX,
        "sources": bindings()
        | {
            "loss": file_digest(HERE.parent / "ricci_timing/loss.py"),
            "plan": file_digest(HERE / "CARRY.md"),
            "producer": file_digest(Path(__file__)),
        },
    }


def spec(seed, pair):
    return {**assignment(seed), "case": "ordinary", "at_226": pair[0], "at_229": pair[1]}


def warm(controller):
    x = controller.policy.controller.last_solution
    require(x is not None, "no warm start")
    return x.copy()


def execute(seed, pair):
    from ..ricci_timing.run import Direct
    from ..ricci_timing.worker import Controller

    modes = dict(zip((226, 229), pair, strict=True))
    updates = []
    diagnostics = []

    class Memory(Direct):
        def __init__(self, events):
            super().__init__(events)
            self.workers = [self.engine] + [Controller() for _ in range(pair.count("warm"))]
            for other in self.workers[1:]:
                same(other.initial, self.initial, "shadow startup changed")
            step = self.engine.policy.step

            def capture(packet, tick, t, *, modeled_elapsed_s):
                command, meta = step(packet, tick, t, modeled_elapsed_s=modeled_elapsed_s)
                if meta["guard"]["reasons"] or tick in (228, 231):
                    solver = meta["controller"]
                    diagnostics.append(
                        {
                            "tick": tick,
                            "status": solver["status"],
                            "iterations": solver.get("iterations"),
                            "reasons": meta["guard"]["reasons"],
                            "residual": solver.get("max_normalized_constraint_residual"),
                        }
                    )
                return command, meta

            self.engine.policy.step = capture

        def start(self, job):
            t = job["tick"]
            if t in (227, 230):
                return None
            mode = modes.get(t, "all")
            args = t, job["observation"], job["last"], job["repeats"]
            if t in modes:
                before = warm(self.engine)
            if mode == "warm":
                # This replica has seen exactly the same previous input stream.
                probe = self.workers.pop()
                same(warm(probe).tolist(), before.tolist(), "shadow warm start changed")
                answer = probe.solve(*args)
                for worker in self.workers:
                    worker.policy.controller.last_solution = warm(probe)
            elif mode != "none":
                answer = self.engine.solve(*args)
                for worker in self.workers[1:]:
                    same(worker.solve(*args), answer, "shadow reply changed")
                if mode == "other":
                    for worker in self.workers:
                        worker.policy.controller.last_solution = before.copy()
            if t in modes:
                updates.append(
                    {
                        "tick": t,
                        "mode": mode,
                        "before": digest(before.tolist()),
                        "after": digest(warm(self.engine).tolist()),
                    }
                )
                # Mask output independently of whether a worker update was retained.
                return None
            return {"reply": answer, "validated": job["target"] + PERIOD}

    run = engine(seed, None)
    run.__globals__["Direct"] = Memory
    raw, verdict = run(spec(seed, pair))
    return {
        "spec": raw["spec"],
        "trace": raw["trace"],
        "verdict": verdict,
        "history": history(raw["events"]),
        "updates": updates,
        "diagnostics": diagnostics,
        "wall_ns": raw["total_ns"],
    }


def review(record, *, replay=False):
    same(record["identity"], identity(), "diagnosis changed")
    folder = HERE / "evidence"
    primary = checked(folder / "index.json", record["identity"]["index"])
    seed = primary["plan"]["seed"]
    cases = dict(zip(CASES, record["trials"], strict=True))
    observed = {}
    rows = []
    for pair, r in cases.items():
        s = spec(seed, pair)
        same(r["spec"], s, "wrong diagnosis")
        verdict = assess(r["trace"], s)
        same(r["verdict"], verdict, "wrong diagnosis score")
        h = r["history"]
        require(len(h) == verdict["ticks"] and len(h) > 231, "truncated trajectory")
        for (tick, mode), u in zip(zip((226, 229), pair, strict=True), r["updates"], strict=True):
            same([u["mode"], u["tick"]], [mode, tick], "wrong intervention")
            if mode in ("none", "other"):
                same(u["before"], u["after"], "unwanted warm update")
            if tick == 226:
                parent, through = cases["none", "none"], 228
            else:
                parent, through = cases[pair[0], "none"], 231
            # Both fallbacks after each intervention agree up to the next
            # possible issue. Application and integration still use the prior command.
            base = parent["history"]
            same(h[:through], base[:through], "intervention changed earlier history")
            same(
                [h[through][0], *h[through][2:]],
                [base[through][0], *base[through][2:]],
                "incorrect application order",
            )
        for i in {("none", "none"): (28, 29), ("all", "all"): (32, 33)}.get(pair, ()):
            actual = checked(folder / f"{i:02}.json.gz", primary["trials"][i])["record"]
            same(h, history(actual["events"]), "measured trajectory changed")
            for k in ("hashes", "rows", "end", "native_task"):
                same(r["trace"][k], actual["trace"][k], "measured endpoint changed")
            observed[i] = verdict["outcome"]
        if replay:
            new = execute(seed, pair)
            for k in ("history", "updates", "diagnostics", "verdict"):
                same(r[k], new[k], "diagnostic replay mismatch")
            for k in ("hashes", "rows", "end", "native_task"):
                same(r["trace"][k], new["trace"][k], "simulation changed")
        rows.append(
            {
                "pair": pair,
                "ticks": len(h),
                "outcome": verdict["outcome"],
                "vs_omission": compare(cases["none", "none"]["history"], h),
                "vetoes": [d for d in r["diagnostics"] if d["reasons"]],
            }
        )
    return {"seed": seed, "matched": observed, "trials": rows, "native_replay": replay}


def acquire(out):
    out.mkdir(parents=True, exist_ok=False)
    inputs = identity()
    start = now()
    seed = checked(HERE / "evidence/index.json", inputs["index"])["plan"]["seed"]
    write_json(out / "start.json", inputs)
    trials = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for i, r in enumerate(pool.map(execute, [seed] * len(CASES), CASES)):
            with (out / f"{i:02}.json.gz").open("xb") as f:
                f.write(gzip.compress(canonical_bytes(r), mtime=0))
            trials.append(r)
            print(*CASES[i], r["verdict"]["outcome"], r["verdict"]["ticks"], flush=True)
    record = {"identity": inputs, "trials": trials, "elapsed_ns": now() - start}
    review(record)
    with (out / "carry.json.gz").open("xb") as f:
        f.write(gzip.compress(canonical_bytes(record), mtime=0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", type=Path)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.acquire:
        acquire(args.acquire)
    else:
        from .pins import CARRY

        print(
            json.dumps(
                review(checked(HERE / "evidence/carry.json.gz", CARRY), replay=args.replay),
                indent=2,
            )
        )
