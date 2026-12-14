"""Can every pair pass while no setting works on all three?"""

import argparse
import itertools
import json
from dataclasses import asdict
from pathlib import Path

from nisayon.engine.io import decode_json, file_digest
from nisayon.engine.lift_regions import _match, _measure, _require, _same, _score, _Study
from nisayon.engine.threshold_cover import minimal_cover, verify_cover
from nisayon.qualification.bundle import _read_bundle

from . import delay, exclusion
from .run import archive, inputs

SCHEMA = "nisayon.lift_threshold.triple.v1"
PLAN = "9bd6398f5ec63be2a7ebb449aa7b5a8843eb6cd8160bb9b30e9f6c4bb0e33a9e"
DELAY = "8c360e56cd5aba7d9b2c57c746974d9c1450edeb54d453cb9d6981bb8870bb77"
SEEDS = (220021, 220026, 220029)
TESTS = (0.014635812491178513, 0.01640268601477146, 0.023789018392562866, 2.0)
CASES = tuple(itertools.product(TESTS, SEEDS))


def _history(folder, context):
    index, data, sha = _read_bundle(
        folder / "delay.nisayon.zip", schema=delay.SCHEMA, identity_field="protocol_sha256"
    )
    _require(sha == DELAY and index["protocol_sha256"] == delay.PLAN, "wrong delay evidence")
    stored = decode_json(data.pop("assessment.json"))
    checked = delay.assess(data, folder)
    _same(checked, stored, "wrong delay result")
    _require(checked["context"] == context, "changed context")
    base, resets, paths = delay._prior(folder, context)
    for i in range(checked["acquired"]):
        paths[f"delay-{i}"] = decode_json(data[f"evidence/discover/{i}.json"])
    bad, groups = {}, {s: [] for s in SEEDS}
    for name, r in paths.items():
        s = r["seed"]
        if s not in groups:
            continue
        region, m = _measure(r)
        groups[s].append((region, r))
        if not m["completed"] or m["updates"] > base[s]["updates"]:
            bad[name] = region
    proof = minimal_cover(bad)
    _require(verify_cover(bad, proof), "triple has an uncovered setting")
    return base, resets, groups, proof


def assess(files, folder):
    study = _Study(files)
    base, resets, groups, proof = _history(folder, study.context)
    study.phase("triple")
    outcomes = {t: {} for t in TESTS}
    overlap = 0
    for i, (t, seed) in enumerate(CASES):
        r, region, m = study.episode("triple", str(i), seed, "direct", t)
        _require(r["reset"] == resets[seed], "different reset")
        hit = False
        for old, path in groups[seed]:
            if old.contains(t):
                _match(r, path)
                hit = True
        overlap += hit
        groups[seed].append((region, r))
        outcomes[t][seed] = m
    for group in groups.values():
        exclusion._consistent(group)
    pairs = []
    for a, b in itertools.combinations(SEEDS, 2):
        witnesses = [
            t
            for t, row in outcomes.items()
            if _score([row[a], row[b]], [base[a], base[b]])["eligible"]
        ]
        pairs.append({"pair": [a, b], "witnesses": witnesses})
    return {
        "context": study.context,
        "delay_sha256": DELAY,
        "cover": asdict(proof),
        "already_covered": overlap,
        "baseline": [base[s] for s in SEEDS],
        "seeds": list(SEEDS),
        "direct": [
            {"threshold": t, "results": [row[s] for s in SEEDS]} for t, row in outcomes.items()
        ],
        "pairs": pairs,
        "all_pairs_pass_separately": all(p["witnesses"] for p in pairs),
        "cost": study.finish(),
        "deployment_decision": "unresolved",
    }


def review(path, expected_sha256, folder):
    index, files, sha = _read_bundle(path, schema=SCHEMA, identity_field="protocol_sha256")
    _require(sha == expected_sha256 and index["protocol_sha256"] == PLAN, "triple pin mismatch")
    saved = decode_json(files.pop("assessment.json"))
    result = assess(files, folder)
    _same(result, saved, "triple report mismatch")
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
