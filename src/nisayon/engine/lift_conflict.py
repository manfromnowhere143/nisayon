"""Verify the three-reset Lift conflict from four linked archives, without search.

This recipient checks the bounded claim only. The full study also checks
enrollment, query order, costs, primary selection and stopping.
"""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

from nisayon.qualification.bundle import _read_bundle
from nisayon.qualification.models import fields

from .io import decode_json
from .lift_regions import _context, _match, _measure, _pin, _require, _same, _score, _split
from .threshold_cover import Cover, verify_cover

# In reverse evidence order. The recipient supplies just the final external pin.
_CHAIN = (
    ("triple", "9bd6398f5ec63be2a7ebb449aa7b5a8843eb6cd8160bb9b30e9f6c4bb0e33a9e", "delay_sha256"),
    ("delay", "c77babf37db1094f817190efac4a8f4ee3f2b5f65b8e5fc07414bcd072387ad0", "prior_sha256"),
    (
        "exclusion",
        "e41ea6f3c833868fa10717eab0e3624a5ac1ffa295b0fd949f617924e1585983",
        "transfer_sha256",
    ),
    ("transfer", "18038e1b3ba04ea1252e3f82e0314d4234d2c10f497c77e2714b9c26943c653d", None),
)
_RESETS = (220021, 220026, 220029)
_POINTS = (0.014635812491178513, 0.01640268601477146, 0.023789018392562866, 2.0)


def _load(folder, expected):
    data = {}
    claim = None
    context = None
    for name, plan, link in _CHAIN:
        _pin(expected)
        index, files, sha = _read_bundle(
            folder / f"{name}.nisayon.zip",
            schema=f"nisayon.lift_threshold.{name}.v1",
            identity_field="protocol_sha256",
        )
        _require(sha == expected and index["protocol_sha256"] == plan, f"wrong {name} pin")
        execution = _context(decode_json(files["evidence/identity.json"]))
        if context is None:
            context = execution
        _require(context == execution, "different runtime")
        report = decode_json(files["assessment.json"])
        if name == "triple":
            claim = report["cover"]
        if link:
            expected = report[link]
        data[name] = files
    return context, claim, data


def _verify(context, claim, data):
    """Check feasibility from the paired trials and impossibility by a supplied cover."""
    starts = {}
    resets = {}

    def take(group, phase, key, seed, mode, setting):
        prefix = f"evidence/{phase}/"
        packet = data[group]
        trial = decode_json(packet[prefix + key + ".json"])
        assignment = decode_json(packet[prefix + key + ".start.json"])
        expected = dict(context=context, seed=seed, mode=mode, threshold=setting)
        _same({k: trial[k] for k in expected}, expected, "changed trial assignment")
        _same(
            assignment,
            {**expected, "process": trial["process"], "order": trial["order"]},
            "start and result differ",
        )
        _require(trial["reset"] == resets.setdefault(seed, trial["reset"]), "changed reset")
        _pin(trial["process"], 32)
        _require(
            trial["process"] == starts.setdefault((group, phase), trial["process"]), "mixed process"
        )
        return trial, *_measure(trial)

    paths = {s: [] for s in _RESETS}
    bad = {}
    base = {}

    def register(name, r, region, m):
        seed = r["seed"]
        paths[seed].append((region, r))
        if not m["completed"] or m["updates"] > base[seed]["updates"]:
            bad[name] = region

    for s in _RESETS:
        _, _, base[s] = take("transfer", "transfer", f"{s}-always", s, "always", None)
        for arm, t in (("alternate", None), ("grid", 0.03125), ("selected", 0.04645225405693054)):
            label = f"{s}-{arm}"
            register(label, *take("transfer", "transfer", label, s, arm, t))
    for group, count, prefix in (("exclusion", 27, ""), ("delay", 14, "delay-")):
        for i in range(count):
            key = str(i)
            start = decode_json(data[group][f"evidence/discover/{key}.start.json"])
            seed = start["seed"]
            if seed not in paths:
                continue
            r, region, m = take(group, "discover", key, seed, "cover", start["threshold"])
            edge, _, _ = take(group, "edges", key, seed, "endpoint", region.last)
            _match(edge, r)
            register(prefix + key, r, region, m)

    # Verify the lower bound from all relevant earlier paths. No direct
    # pair witness is permitted to close a hole in this earlier proof.
    fields(claim, {"chosen", "witnesses", "gaps"})
    _same(claim["gaps"], [], "incomplete certificate")
    proof = Cover(tuple(claim["chosen"]), tuple(claim["witnesses"]), ())
    _require(verify_cover(bad, proof), "incomplete domain")
    matrix = {}
    for i, (t, s) in enumerate(itertools.product(_POINTS, _RESETS)):
        r, region, metrics = take("triple", "triple", str(i), s, "direct", t)
        matrix[s, t] = metrics
        paths[s].append((region, r))
    _require(len(set(starts.values())) == len(starts), "process reused across phases")
    for group in paths.values():
        ordered = sorted(group, key=lambda item: item[0].first)
        for (left, a), (right, b) in zip(ordered, ordered[1:], strict=False):
            if left == right:
                _match(a, b)
            else:
                _require(left.last < right.first, "different paths overlap")
                _split(a, b)

    pairs = []
    for a, b in itertools.combinations(_RESETS, 2):
        settings = [
            t
            for t in _POINTS
            if _score([matrix[a, t], matrix[b, t]], [base[a], base[b]])["eligible"]
        ]
        pairs.append({"pair": [a, b], "witnesses": settings})
    return {
        "scope": "Three exposed deterministic Lift resets under the declared sender",
        "context": context,
        "pairs": pairs,
        "each_pair_passes_separately": all(p["witnesses"] for p in pairs),
        "joint_even_if_delay_allowed": "infeasible",
        "violating_intervals": len(bad),
        "minimum_cover_size": len(proof.chosen),
        "deployment_decision": "unresolved",
    }


def review(folder: Path, *, expected_sha256: str) -> dict:
    """The trusted SHA-256 is for triple.nisayon.zip. The other names are fixed."""
    try:
        return _verify(*_load(Path(folder), expected_sha256))
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("malformed conflict evidence") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        report = review(args.folder, expected_sha256=args.sha256)
    except (ValueError, OSError) as err:
        parser.exit(2, f"invalid evidence: {err}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
