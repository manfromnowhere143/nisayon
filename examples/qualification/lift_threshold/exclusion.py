"""Check the exclusion question on exposed Lift resets. No policy or physics imports."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from nisayon.engine.io import decode_json, file_digest
from nisayon.engine.lift_regions import _match, _measure, _require, _same, _split, _Study
from nisayon.engine.threshold_cover import minimal_cover, verify_cover
from nisayon.qualification.bundle import _read_bundle

from . import review_transfer
from .run import archive, inputs

SCHEMA = "nisayon.lift_threshold.exclusion.v1"
PLAN = "e41ea6f3c833868fa10717eab0e3624a5ac1ffa295b0fd949f617924e1585983"
TRANSFER = "616ba20f5860f3f1f7a0e8f3a938c5f935b20e6416d35b7b450bd7446118b0f3"
ORDER = (220026, 220029, 220003, 220013, 220021, 220028, 220030, 220031)


def _retained(path):
    index, data, sha = _read_bundle(
        path, schema=review_transfer.SCHEMA, identity_field="protocol_sha256"
    )
    _require(
        sha == TRANSFER and index["protocol_sha256"] == review_transfer.PLAN,
        "wrong transfer evidence",
    )
    saved = decode_json(data.pop("assessment.json"))
    actual = review_transfer.assess(data)
    _same(actual, saved, "transfer report mismatch")
    return actual, data


def _consistent(group):
    ordered = sorted(group, key=lambda item: (item[0].first, item[0].last))
    for (left, a), (right, b) in zip(ordered, ordered[1:], strict=False):
        if left == right:
            _match(a, b)
        else:
            _require(left.last < right.first, "incompatible regions for one reset")
            _split(a, b)


def analyze(transfer, context, acquire):
    """Replay the frozen query order. Only a failed obligation excludes other resets."""
    original, data = _retained(transfer)
    _require(original["context"] == context, "different execution context")
    baselines, resets, covered, history = {}, {}, {}, {}
    excluded, violations = {}, {}

    def record(name, seed, r):
        _require(r["reset"] == resets[seed], "reset differs from original panel")
        region, metrics = _measure(r)
        if r["mode"] == "cover":
            _same(r["region"], [region.first, region.last], "incorrect path region")
        covered[seed][name] = region
        history[seed].append((region, r))
        base = baselines[seed]
        if (
            not metrics["completed"]
            or metrics["calls"] > base["calls"]
            or metrics["updates"] > base["updates"]
        ):
            excluded[name] = region
            violations[name] = dict(seed=seed, **asdict(region), **metrics, always=base)

    for seed in original["assigned_seeds"]:
        prefix = f"evidence/transfer/{seed}-"
        reference = decode_json(data[prefix + "always.json"])
        resets[seed] = reference["reset"]
        baselines[seed] = _measure(reference)[1]
        covered[seed], history[seed] = {}, []
        for arm in ("alternate", "grid", "selected"):
            record(f"{seed}-{arm}", seed, decode_json(data[prefix + arm + ".json"]))
    initial = minimal_cover(excluded)
    issued = 0
    for seed in ORDER:
        while issued < 192:
            todo = minimal_cover(excluded | covered[seed]).gaps
            if not todo:
                break
            t = todo[0].first
            r = acquire(issued, seed, t)
            _same([r["seed"], r["mode"], r["threshold"]], [seed, "cover", t], "wrong probe")
            record(str(issued), seed, r)
            issued += 1
        if not minimal_cover(excluded).gaps or issued == 192:
            break
    for group in history.values():
        _consistent(group)
    proof = minimal_cover(excluded)
    complete = verify_cover(excluded, proof)
    return {
        "transfer_sha256": TRANSFER,
        "context": context,
        "initial_gaps": [asdict(g) for g in initial.gaps],
        "acquired": issued,
        "violations": violations,
        "certificate": asdict(proof),
        "fixed_family": "excluded" if complete else "unresolved",
        "deployment_decision": "unresolved",
    }


def assess(files, transfer):
    study = _Study(files)
    study.phase("discover")
    study.phase("edges")

    def read(i, seed, t):
        r, region, _ = study.episode("discover", str(i), seed, "cover", t)
        edge, _, _ = study.episode("edges", str(i), seed, "endpoint", region.last)
        _match(edge, r)
        return r

    result = analyze(transfer, study.context, read)
    return {**result, "cost": study.finish()}


def review(path, expected_sha256, transfer):
    index, files, sha = _read_bundle(path, schema=SCHEMA, identity_field="protocol_sha256")
    _require(sha == expected_sha256 and index["protocol_sha256"] == PLAN, "exclusion pin mismatch")
    saved = decode_json(files.pop("assessment.json"))
    result = assess(files, transfer)
    _same(result, saved, "exclusion report mismatch")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--transfer", required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sha256")
    group.add_argument("--export", type=Path)
    args = parser.parse_args()
    pin = args.sha256
    if args.export:
        files = inputs(args.export)
        result = assess(files, args.transfer)
        with args.bundle.open("xb") as stream:
            stream.write(archive(files, result, PLAN, SCHEMA))
        pin = file_digest(args.bundle)
    result = review(args.bundle, pin, args.transfer)
    print(json.dumps({"sha256": pin, **result}, indent=2))


if __name__ == "__main__":
    main()
