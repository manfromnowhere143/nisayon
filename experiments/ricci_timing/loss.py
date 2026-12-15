"""Re-integrate two interventions independently. Wall times are never imputed."""

import argparse
import gzip
import json
from pathlib import Path
from time import monotonic_ns

from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from .contract import PERIOD
from .review import RECORDS, checked
from .transfer import assignment, engine, sources

HERE = Path(__file__).parent
KEYS = ("sensor", "issued", "applied", "drive", "physics")
MASKS = ((False, False), (True, False), (False, True), (True, True))


def identity():
    from .pins import TRANSFER

    return {
        "plan": file_digest(HERE / "LOSS.md"),
        "producer": file_digest(Path(__file__)),
        "timed": TRANSFER,
        "sources": sources(),
    }


def history(rows):
    return [[r[k] if k != "issued" else digest(r[k]) for k in KEYS] for r in rows]


def compare(left, right):
    return {
        k: next(
            (t for t, (a, b) in enumerate(zip(left, right, strict=False)) if a[j] != b[j]), None
        )
        for j, k in enumerate(KEYS)
    }


def execute(seed, discard, skip):
    from .run import Direct

    log = []

    class Trial(Direct):
        def __init__(self, events):
            super().__init__(events)
            # Intercept only this fresh instance, after each native computation.
            policy = self.engine.policy
            solve = policy.step

            def observe(packet, tick, now, *, modeled_elapsed_s):
                command, meta = solve(packet, tick, now, modeled_elapsed_s=modeled_elapsed_s)
                if meta["guard"]["reasons"] or tick in (134, 135, 447, 448, 449):
                    result = meta["controller"]
                    log.append(
                        {
                            "tick": tick,
                            "reasons": meta["guard"]["reasons"],
                            "status": result["status"],
                            "phase_s": policy.task_time,
                            "residual": result.get("max_normalized_constraint_residual"),
                        }
                    )
                return command, meta

            policy.step = observe

        def start(self, job):
            if skip and job["tick"] == 135:
                return None
            return super().start(job)

        def select(self, slot, target):
            if discard and target == 134 * PERIOD:
                return None
            return super().select(slot, target)

    run = engine(seed, None)
    run.__globals__["Direct"] = Trial
    spec = {**assignment(seed), "case": "ordinary", "discard": discard, "skip": skip}
    result, verdict = run(spec)
    return {
        "spec": spec,
        "trace": result["trace"],
        "verdict": verdict,
        "history": history(result["events"]),
        "diagnostics": log,
        "wall_ns": result["total_ns"],
    }


def review(packet, *, replay=False):
    same(packet["identity"], identity(), "changed diagnosis")
    frame = checked(RECORDS / "transfer/index.json", identity()["timed"])
    seeds = frame["plan"]["seeds"]
    rows = []
    for i, (seed, block) in enumerate(zip(seeds, packet["blocks"], strict=True)):
        parent = block[0]["history"]
        for (discard, skip), record in zip(MASKS, block, strict=True):
            spec = {**assignment(seed), "case": "ordinary", "discard": discard, "skip": skip}
            same(record["spec"], spec, "wrong intervention")
            trace = record["trace"]
            verdict = assess(trace, spec)
            same(record["verdict"], verdict, "inconsistent score")
            h = record["history"]
            require(len(h) == verdict["ticks"] and len(h) > 135, "truncated history")
            diff = compare(parent, h)
            if discard or skip:
                t = 134 if discard else 135
                require(
                    parent[:t] == h[:t] and parent[t][0] == h[t][0] and parent[t][2:] == h[t][2:],
                    "prefix or actuation delay changed",
                )
            if i == 0 and discard == skip:
                j = 1 if discard else 2
                actual = checked(RECORDS / f"transfer/{j}.json.gz", frame["trials"][j]["sha256"])
                same(h, history(actual["events"]), "timed path did not reproduce")
                for key in ("hashes", "end", "rows"):
                    same(trace[key], actual["trace"][key], "timed endpoint mismatch")
            if replay:
                fresh = execute(seed, discard, skip)
                for key in ("spec", "verdict", "history", "diagnostics"):
                    same(record[key], fresh[key], f"replay mismatch in {key}")
                for key in ("rows", "hashes", "end"):
                    same(trace[key], fresh["trace"][key], "trajectory changed")
            rows.append(
                {
                    "seed": seed,
                    "discard": discard,
                    "skip": skip,
                    "ticks": verdict["ticks"],
                    "outcome": verdict["outcome"],
                    "first_change": diff,
                    "diagnostics": record["diagnostics"],
                }
            )
    return rows


def acquire(out):
    out.mkdir(parents=True, exist_ok=False)
    start = monotonic_ns()
    frame = checked(RECORDS / "transfer/index.json", identity()["timed"])
    write_json(out / "start.json", identity())
    blocks = []
    for seed in frame["plan"]["seeds"]:
        block = []
        for discard, skip in MASKS:
            row = execute(seed, discard, skip)
            with (out / f"{seed}-{len(block)}.json.gz").open("xb") as f:
                f.write(gzip.compress(canonical_bytes(row), mtime=0))
            block.append(row)
            print(
                seed, discard, skip, row["verdict"]["outcome"], row["verdict"]["ticks"], flush=True
            )
        blocks.append(block)
    packet = {"identity": identity(), "blocks": blocks, "elapsed_ns": monotonic_ns() - start}
    review(packet)
    with (out / "loss.json.gz").open("xb") as f:
        f.write(gzip.compress(canonical_bytes(packet), mtime=0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", type=Path)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.acquire:
        acquire(args.acquire)
    else:
        from .pins import LOSS

        print(
            json.dumps(
                review(checked(RECORDS / "loss.json.gz", LOSS), replay=args.replay), indent=2
            )
        )
