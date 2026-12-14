"""Recompute the least possible worst completion delay on the exposed Lift panel."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from nisayon.engine.io import decode_json, file_digest
from nisayon.engine.lift_regions import _match, _measure, _require, _same, _Study
from nisayon.engine.threshold_cover import minimal_cover, verify_cover
from nisayon.qualification.bundle import _read_bundle

from . import exclusion
from .run import archive, inputs

SCHEMA = "nisayon.lift_threshold.delay.v1"
PLAN = "c77babf37db1094f817190efac4a8f4ee3f2b5f65b8e5fc07414bcd072387ad0"
EXCLUDED = "b33f88d9ec8ddb7bab9ec88c55b799dd2f677a271ad758e37ddd026fd939b852"


def _prior(folder, context):
    transfer = folder / "transfer.nisayon.zip"
    index, files, sha = _read_bundle(
        folder / "exclusion.nisayon.zip", schema=exclusion.SCHEMA, identity_field="protocol_sha256"
    )
    _require(sha == EXCLUDED and index["protocol_sha256"] == exclusion.PLAN, "wrong exclusion")
    saved = decode_json(files.pop("assessment.json"))
    checked = exclusion.assess(files, transfer)
    _same(saved, checked, "wrong exclusion result")
    _require(checked["context"] == context, "context changed")
    original, data = exclusion._retained(transfer)
    seeds = original["assigned_seeds"]
    base = dict(zip(seeds, original["per_reset"]["always"], strict=True))
    _require(not base[220026]["completed"], "strict saving implication unavailable")
    resets = {}
    paths = {}
    for seed in seeds:
        prefix = f"evidence/transfer/{seed}-"
        resets[seed] = decode_json(data[prefix + "always.json"])["reset"]
        for arm in ("alternate", "grid", "selected"):
            paths[f"{seed}-{arm}"] = decode_json(data[prefix + arm + ".json"])
    for i in range(checked["acquired"]):
        paths[str(i)] = decode_json(files[f"evidence/discover/{i}.json"])
    return base, resets, paths


def analyze(folder, context, acquire):
    base, resets, retained = _prior(folder, context)
    order = [*exclusion.ORDER, *sorted(set(base) - set(exclusion.ORDER))]
    by_seed = {s: [] for s in base}
    penalties = {}

    def add(name, r):
        region, m = _measure(r)
        seed = r["seed"]
        _require(r["reset"] == resets[seed], "different sampled reset")
        if r["mode"] == "cover":
            _same(r["region"], [region.first, region.last], "wrong region")
        loss = max(0, m["calls"] - base[seed]["calls"])
        if not m["completed"] or m["updates"] > base[seed]["updates"]:
            loss = None
        by_seed[seed].append((region, name, r, m))
        penalties[name] = (region, loss)

    for name, r in retained.items():
        add(name, r)
    issued = 0
    lower = None
    upper = None
    budget = 0
    matched = {}
    while budget <= 60:
        bad = {k: r for k, (r, lost) in penalties.items() if lost is None or lost > budget}
        proof = minimal_cover(bad)
        if verify_cover(bad, proof):
            lower = {"budget": budget, **asdict(proof)}
            budget += 1
            continue
        t = proof.gaps[0].first
        chosen = {}
        for seed in order:
            hit = next((p for p in by_seed[seed] if p[0].contains(t)), None)
            if hit is None:
                break
            chosen[seed] = hit
        else:
            metrics = [
                {"seed": s, "source": name, **m, "delta": m["calls"] - base[s]["calls"]}
                for s, (_, name, _, m) in chosen.items()
            ]
            sends = sum(m["updates"] for m in metrics)
            _require(sends < sum(m["updates"] for m in base.values()), "no aggregate saving")
            _require(max(0, max(m["delta"] for m in metrics)) == budget, "inconsistent bound")
            upper = {
                "threshold": t,
                "last": min(p[0].last for p in chosen.values()),
                "updates": sends,
                "calls": sum(m["calls"] for m in metrics),
                "resets": metrics,
            }
            matched = {s: p[2] for s, p in chosen.items()}
            break
        if issued == 160:
            break
        r = acquire(issued, seed, t)
        _same([r["seed"], r["mode"], r["threshold"]], [seed, "cover", t], "wrong delay query")
        add(f"delay-{issued}", r)
        issued += 1

    for group in by_seed.values():
        exclusion._consistent([(r, path) for r, _, path, _ in group])
    status = "exact" if upper else ("infeasible" if budget > 60 else "unresolved")
    return {
        "context": context,
        "prior_sha256": EXCLUDED,
        "acquired": issued,
        "status": status,
        "least_delay_calls": budget if upper else None,
        "lower_bound": lower,
        "witness": upper,
        "deployment_decision": "unresolved",
    }, matched


def assess(files, folder):
    study = _Study(files)
    study.phase("discover")
    study.phase("edges")

    def read(i, seed, t):
        r, region, _ = study.episode("discover", str(i), seed, "cover", t)
        edge, _, _ = study.episode("edges", str(i), seed, "endpoint", region.last)
        _match(edge, r)
        return r

    result, matched = analyze(folder, study.context, read)
    if matched:
        study.phase("witness")
        t = result["witness"]["threshold"]
        for seed, path in matched.items():
            r, _, _ = study.episode("witness", str(seed), seed, "witness", t)
            _require(r["reset"] == path["reset"], "different witness reset")
            _match(r, path)
    return {**result, "cost": study.finish()}


def review(path, expected_sha256, folder):
    index, files, sha = _read_bundle(path, schema=SCHEMA, identity_field="protocol_sha256")
    _require(sha == expected_sha256 and index["protocol_sha256"] == PLAN, "delay pin mismatch")
    saved = decode_json(files.pop("assessment.json"))
    result = assess(files, folder)
    _same(result, saved, "delay report mismatch")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--prior", type=Path, required=True)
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
