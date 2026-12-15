"""Check the exposed example under a controlled schedule before enrolling new resets."""

import argparse
import gzip
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest

from ..ricci_boundary import carry
from ..ricci_boundary.pins import CARRY
from ..ricci_timing.loss import history
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import assignment
from .protocol import ARMS

HERE = Path(__file__).parent
EXPOSED = 3785845827


def development():
    from .trial import controlled

    previous = checked(carry.HERE / "evidence/carry.json.gz", CARRY)
    same(carry.review(previous)["seed"], EXPOSED, "wrong development reset")
    ref = dict(zip(carry.CASES, previous["trials"], strict=True))
    results = {}
    for arm in ARMS:
        spec = {**assignment(EXPOSED), "case": "ordinary", "arm": arm, "holds": [226, 229]}
        record, verdict, jobs = controlled(spec)
        h = history(record["events"])
        calls = {job["tick"]: job for job in jobs}
        if arm in ("A", "B", "C"):
            expected = ref[("other", "other") if arm == "C" else ("all", "all")]
            same(h, expected["history"], "changed development trajectory")
            same(verdict, expected["verdict"], "changed development verdict")
            for u in expected["updates"]:
                for k in ("before", "after"):
                    same(calls[u["tick"]][k], u[k], "wrong carried vector")
        if arm in ("B", "C", "D"):
            same(
                [j["estimate"] for j in jobs if j["tick"] <= 228],
                [j["estimate"] for j in results["A"]["jobs"] if j["tick"] <= 228],
                "premature sensor difference",
            )
        if arm == "D":
            for t in spec["holds"]:
                require(
                    calls[t]["after"] is None and calls[t + 2]["before"] is None,
                    "failure to clear initialization",
                )
        results[arm] = {"verdict": verdict, "history": digest(h), "jobs": jobs}
        print(
            arm,
            verdict["outcome"],
            verdict["ticks"],
            [r["tick"] for r in jobs if r["reasons"]],
            flush=True,
        )
    same(results["A"], results["B"], "feedback alone changed fixed result")
    return {"prior": CARRY, "plan": file_digest(HERE / "DEVELOPMENT.md"), "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    data = development()
    if args.save:
        with args.save.open("xb") as stream:
            stream.write(gzip.compress(canonical_bytes(data), mtime=0))
    else:
        from .pins import DEVELOPMENT

        same(
            data, checked(HERE / "evidence/development.json.gz", DEVELOPMENT), "development changed"
        )
