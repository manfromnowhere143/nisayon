"""Acquire the assigned trials once in order. A failure leaves its start on disk."""

import argparse
import gzip
import secrets
from pathlib import Path
from time import monotonic_ns as clock

from examples.qualification.contact_transition import native
from nisayon.engine.contact_rules import assess, same
from nisayon.engine.io import canonical_bytes, file_digest, write_json

from .study import CONDITIONS, COUNT, check_design, sources, treatment
from .trial import live


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    start = clock()
    plan = {
        "id": secrets.token_hex(32),
        "sources": sources(),
        "native": native.bindings(),
        "seeds": [2**31 + secrets.randbits(31) for _ in CONDITIONS],
    }
    check_design(plan)
    write_json(out / "plan.json", plan)
    trials = []
    for i in range(COUNT):
        spec = treatment(plan, i)
        write_json(out / f"{i:02}.start.json", spec)
        try:
            packet = live(spec)
            path = out / f"{i:02}.json.gz"
            with path.open("xb") as stream:
                stream.write(gzip.compress(canonical_bytes(packet), compresslevel=6, mtime=0))
            same(plan["sources"], sources(), "changed experiment")
            trials.append(file_digest(path))
            verdict = assess(packet["record"]["trace"], spec)
            print(i, spec["arm"], verdict["outcome"], verdict["ticks"], flush=True)
        except BaseException as exc:
            write_json(
                out / f"{i:02}.failure.json", {"error": type(exc).__name__, "ns": clock() - start}
            )
            raise
    write_json(out / "index.json", {"plan": plan, "trials": trials, "elapsed_ns": clock() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory)
