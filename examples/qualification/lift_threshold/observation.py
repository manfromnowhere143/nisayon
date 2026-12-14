"""How much uncertainty can the first proposal tolerate on the exposed Lift panel?"""

import argparse
import json
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

from nisayon.engine.action_regions import check_path
from nisayon.engine.io import decode_json, file_digest
from nisayon.engine.lift_regions import _match, _measure, _require, _same, _Study
from nisayon.engine.threshold_cover import minimal_cover, verify_cover
from nisayon.qualification.bundle import _read_bundle

from . import check, exclusion, review_transfer, triple
from .decision import PLAN, SCHEMA, Panel
from .run import archive, inputs

PIVOT = 220026
LIMIT = 24


def _blocks(x):
    """Without the one missed reset, every block has the same witness, zero."""
    order = sorted(x, key=x.get)
    k = order.index(PIVOT)
    return sorted(
        ((x[order[j]] - x[order[i]]) / 2, i, j, order[i : j + 1])
        for i in range(k + 1)
        for j in range(k, len(order))
    )


def _prior(folder):
    # These paths may propose where to look, never certify the new installation.
    parent = check.PINS["triple"][1]
    result = triple.review(folder / "triple.nisayon.zip", parent, folder)
    groups = dict(check._all(folder))
    baseline = {r["seed"]: r for r in groups["transfer"] if r["mode"] == "always"}
    rows = {
        f"{name}-{r['mode']}-{r['order']}": r
        for name in ("transfer", "exclusion", "delay", "triple")
        for r in groups[name]
    }
    _require(len(rows) == sum(len(groups[k]) for k in groups if k != "lift"), "duplicate trial")
    return baseline, rows, result["context"]


def analyze(folder, context, acquire):
    baseline, prior, original = _prior(folder)
    x = {s: Fraction(r["rows"][0][0][0]) for s, r in baseline.items()}
    _require(len(set(x.values())) == len(x) == 32, "expected distinct proposals")
    base = {s: _measure(r)[1] for s, r in baseline.items()}
    _require([s for s, b in base.items() if not b["completed"]] == [PIVOT], "changed miss")
    paths = {s: [] for s in x}

    def add(key, r, source):
        seed = r["seed"]
        b = baseline[seed]
        _require(r["context"] == source and r["reset"] == b["reset"], "wrong source")
        _same(r["rows"][0], b["rows"][0], "first observation changed")
        region, m = _measure(r)
        if region is None:
            region = check_path(*([row[i] for row in r["rows"]] for i in range(3)), threshold=0.0)
        ok = (
            m["completed"]
            and m["calls"] <= base[seed]["calls"]
            and m["updates"] <= base[seed]["updates"]
        )
        _require(
            not ok or seed != PIVOT or m["updates"] < base[seed]["updates"], "no saving on repair"
        )
        paths[seed].append((region, r, key, ok))
        exclusion._consistent([(a, p) for a, p, _, _ in paths[seed]])

    for name, row in prior.items():
        add(name, row, original)
    accepted = []
    issued = 0

    def finish(status, limit, block, cover=None):
        requests = {(s, None): baseline[s] for s in sorted(baseline)}
        for success in accepted:
            t = success["threshold"]
            for s in success["block"]:
                requests[s, t] = next(r for a, r, _, ok in paths[s] if ok and a.contains(t))
        if cover:
            by_key = {key: (s, a.first, r) for s in block for a, r, key, ok in paths[s] if not ok}
            for key in cover["chosen"]:
                s, t, r = by_key[key]
                requests[s, t] = r
        if len(requests) > 160:
            requests.clear()
            status = "unresolved"
        return dict(
            context=context,
            planning_context=original,
            parent_sha256=check.PINS["triple"][1],
            status=status,
            acquired=issued,
            radius=str(limit),
            block=block,
            cover=cover,
            smaller_blocks=accepted,
            deployment_decision="unresolved",
        ), requests

    for radius, _, _, block in _blocks(x):
        while True:
            bad = {name: a for s in block for a, _, name, ok in paths[s] if not ok}
            proof = minimal_cover(bad)
            if verify_cover(bad, proof):
                return finish("first_conflict", radius, block, asdict(proof))
            t = proof.gaps[0].first
            order = [PIVOT] + [s for s in block if s != PIVOT]
            missing = next(
                (s for s in order if not any(a.contains(t) for a, _, _, _ in paths[s])), None
            )
            if missing is None:
                accepted.append(dict(radius=str(radius), block=block, threshold=t))
                break
            if issued == LIMIT:
                return finish("unresolved", radius, block)
            path = acquire(issued, missing, t)
            _same(
                [path["seed"], path["mode"], path["threshold"]],
                [missing, "cover", t],
                "wrong query",
            )
            add(f"new-{issued}", path, context)
            issued += 1
    raise ValueError("missing known fixed-setting conflict")


def assess(files, folder):
    study = _Study(files)
    study.phase("discover")
    study.phase("edges")

    def read(i, seed, t):
        r, region, _ = study.episode("discover", str(i), seed, "cover", t)
        edge, _, _ = study.episode("edges", str(i), seed, "endpoint", region.last)
        _match(r, edge)
        return r

    result, requests = analyze(folder, study.context, read)
    study.phase("confirm")
    fresh = []
    for i, ((s, t), old) in enumerate(requests.items()):
        mode = "always" if t is None else "direct"
        r, _, _ = study.episode("confirm", str(i), s, mode, t)
        _same(old["reset"], r["reset"], "different confirmation reset")
        _match(r, old)
        fresh.append(r)
    evidence = {}
    if result["status"] == "first_conflict":
        direct = Panel(fresh).boundary()
        _require(
            direct["status"] == "no_common_setting" and direct["error"] == result["radius"],
            "current direct trials cannot establish the proposed limit",
        )
        evidence["direct"] = direct
    return {**result, **evidence, "cost": study.finish()}


def review(path, expected_sha256, folder):
    index, files, sha = _read_bundle(path, schema=SCHEMA, identity_field="protocol_sha256")
    _require(
        sha == expected_sha256 and index["protocol_sha256"] == PLAN, "observation pin mismatch"
    )
    saved = decode_json(files.pop("assessment.json"))
    result = assess(files, folder)
    _same(result, saved, "observation report mismatch")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--prior", type=Path, default=review_transfer.RESULT)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sha256")
    group.add_argument("--export", type=Path)
    args = parser.parse_args()
    pin = args.sha256
    if args.export:
        files = inputs(args.export)
        result = assess(files, args.prior)
        with args.bundle.open("xb") as stream:
            stream.write(archive(files, result, PLAN, SCHEMA))
        pin = file_digest(args.bundle)
    print(json.dumps({"sha256": pin, **review(args.bundle, pin, args.prior)}, indent=2))


if __name__ == "__main__":
    main()
