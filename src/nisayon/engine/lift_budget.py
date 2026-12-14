"""Verify the three Lift packets and compare frozen choices under a common send cap."""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from fractions import Fraction
from pathlib import Path

from nisayon.qualification.bundle import _materialize, _read_bundle

from . import lift_panels as panels
from .action_regions import _vector
from .io import decode_json
from .lift_receipts import check_assignment, paired_results
from .lift_regions import _match, _measure, _require, _same, _Study, _trajectory
from .reading_policy import Rule

SCHEMA = "nisayon.lift_threshold.quota.v1"
CHALLENGE = "dd576ac4466cff0107a591809745e446077f147d9d691c4ebb37942a12a6c546"
B_PLAN = "ffd44afa60cd862dda4461af92e7584ac2d2d57d7c2abae4e95c7f9a3b460853"
QUOTA_PLAN = "707e3c08238829018acbc2c109fd9d5625b3fd0a6292765f008389bcb58a716a"
PERIODIC = ("omit2", "omit3", "omit4")
ORDER = (*PERIODIC, *panels.FIXED, "robust")


def _quota(record):
    """Locate the omitted command from proposals alone, one block at a time."""
    reached = _trajectory(record)
    rows = record["rows"]
    mode = record["mode"]
    total = 0
    for pos in range(0, len(rows), 4):
        block = rows[pos : pos + 4]
        proposals = [_vector(r[0]) for r in block]
        if mode in PERIODIC:
            omit = PERIODIC.index(mode) + 1
        else:
            # Until the first hold every preceding proposal was issued.
            omit = next(
                (
                    j
                    for j in (1, 2)
                    if j < len(block)
                    and all(
                        abs(a - b) <= record["threshold"]
                        for a, b in zip(proposals[j], proposals[j - 1], strict=True)
                    )
                ),
                3,
            )
        for j, row in enumerate(block):
            _require(row[2] is (j != omit), "incorrect send under quota")
            _same(row[1], list(proposals[j - 1 if j == omit else j]), "wrong input under quota")
            total += int(row[2])
    return None, {"completed": reached, "calls": len(rows), "updates": total}


def _admissible(m, b):
    return m["completed"] and m["calls"] <= b["calls"] and m["updates"] <= b["updates"]


def _compare(metrics, reference, seeds):
    results = {}
    for name, rows in metrics.items():
        r = paired_results(rows, reference, seeds)
        bad, credit, signed = [], 0, []
        for seed, m, b in zip(seeds, rows, reference, strict=True):
            delta = b["updates"] - m["updates"]
            signed.append(delta)
            if _admissible(m, b):
                credit += delta
            else:
                bad.append(seed)
        results[name] = {
            **r,
            "violations": bad,
            "saving_on_conforming": credit,
            "paired_savings": signed,
            "net_saving": sum(signed),
        }
    return results


def _explain(rule, metrics, reference, seeds, readings):
    """Use only complete executions. Let every copied reading vary over its closed interval."""
    lower = upper = 0
    selection, precision, impossible = [], [], []
    for i, (seed, x, b) in enumerate(zip(seeds, readings, reference, strict=True)):
        options = [metrics[k][i] for k in panels.FIXED]
        possible = rule.possible(x, panels.ERROR)
        savings = [b["updates"] - options[j]["updates"] for j in possible]
        lower += min(savings)
        upper += max(savings)
        valid = [_admissible(m, b) for m in options]
        if not any(valid):
            impossible.append(seed)
        elif not valid[rule.choose(x)]:
            selection.append(seed)
        elif not all(valid[j] for j in possible):
            precision.append(seed)
    return dict(
        signed_saving_range=[lower, upper],
        no_menu_choice=impossible,
        exact_selection_failure=selection,
        additional_at_bounded_error=precision,
    )


def _witnesses(metrics, reference, seeds, readings, frontier):
    """A short certificate specific to B. This is a post-test diagnosis.

    Keep a maximum-only reset iff its possible readings miss every reset
    rejecting maximum. Choose maximum throughout the retained intervals
    and intermediate elsewhere. The disjoint nearest conflicts prove
    that dropping fewer resets cannot work. Check the construction's
    premises rather than assuming that every table has this form.
    """
    options = {
        s: {k for k in panels.FIXED if _admissible(metrics[k][i], reference[i])}
        for i, s in enumerate(seeds)
    }
    x = dict(zip(seeds, readings, strict=True))
    needed = [s for s, opts in options.items() if "intermediate" not in opts]
    reject = [s for s, opts in options.items() if "maximum" not in opts]
    _require(
        len(needed) == 2 and all(options[s] == {"maximum"} for s in needed) and reject,
        "unsupported two-setting proof",
    )
    edges = []
    endpoints = set()
    for s in needed:
        radius, t = min((abs(x[s] - x[r]) / 2, r) for r in reject)
        _require(radius > 0 and not endpoints.intersection({s, t}), "overlapping conflict pairs")
        endpoints.update((s, t))
        edges.append(
            dict(
                radius=str(radius),
                requires_alternation=s,
                forbids_alternation=t,
                readings=[str(x[s]), str(x[t])],
                shared_reading=str((x[s] + x[t]) / 2),
                allowed=[sorted(options[s]), sorted(options[t])],
            )
        )
    edges.sort(key=lambda e: Fraction(e["radius"]))
    # The independent count can change only at the two contacts. Verify
    # both the locations and the values, including the exact initial case.
    radii = [Fraction(e["radius"]) for e in edges]
    changes = [
        (Fraction(item["radius"]), item["violations"])
        for i, item in enumerate(frontier)
        if not i or frontier[i - 1]["violations"] != item["violations"]
    ]
    expected = [(r, sum(d <= r for d in radii)) for r in sorted({Fraction(0), *radii})]
    _require(changes == expected, "minimum failure count differs from direct proof")
    return edges


def _rule(row):
    return Rule(
        tuple(map(Fraction, row["cuts"])), tuple(row["indices"]), tuple(row["right_on_tie"])
    )


def _pinned(data, report):
    pin = hashlib.sha256(data["frozen.json"]).hexdigest()
    _require(pin == QUOTA_PLAN, "wrong equal-budget enrollment")
    _require(
        report["B"]["prospective"] and report["B"]["frozen_sha256"] == B_PLAN,
        "requires the original B assignments",
    )
    f = decode_json(data["frozen.json"])
    _same(f["condition_seeds"], {"transfer": panels.seeds("B")}, "wrong paired resets")
    _same(f["order"], list(ORDER), "changed schedule")
    _same(
        f["arms"],
        {
            **dict.fromkeys(PERIODIC),
            **dict(zip(panels.FIXED, panels.MENU, strict=True)),
            "robust": report["rules"]["robust"],
        },
        "changed budget selector",
    )
    _require(
        f["primary_sha256"] == B_PLAN and f["protocol_sha256"] == CHALLENGE,
        "changed enrollment or amendment",
    )
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        _materialize(data, root)
        fresh = check_assignment(root, data, f, pin, CHALLENGE, "matched_budget")
    _require(not fresh, "budget replays cannot be new assignments")
    return f


def assess(folder, files, parent):
    # The B review verifies A, derives the fitted rules and checks all direct controls.
    report = panels.review(folder, expected_sha256=parent)
    core, _ = panels.load(folder / "B.nisayon.zip", parent)
    data = {k.removeprefix("evidence/"): v for k, v in files.items()}
    _require(
        len(data) == len(files) and all(k.startswith("evidence/") for k in files),
        "unexpected member",
    )
    frozen = _pinned(data, report)
    study = _Study(
        {
            k: v
            for k, v in files.items()
            if k == "evidence/identity.json" or k.startswith("evidence/transfer/")
        },
        sources=panels.INPUTS,
    )
    _require(
        study.context == report["B"]["context"] == frozen["original_context"],
        "wrong runtime under quota",
    )
    study.phase("transfer")
    rules = {k: _rule(row) for k, row in report["rules"].items()}
    rule = rules["robust"]
    seeds = panels.seeds("B")
    metrics = {k: [] for k in ORDER}
    direct = {k: [] for k in report["B"]["arms"]}
    readings = []
    for i, s in enumerate(seeds):
        for name in direct:
            d = decode_json(core[f"evidence/transfer/{s}-{name}.json"])
            direct[name].append(_measure(d)[1])
            if name == "always":
                base = d
        x = Fraction(base["rows"][0][0][0])
        readings.append(x)
        paths = {}
        for name in ORDER[i % len(ORDER) :] + ORDER[: i % len(ORDER)]:
            adaptive = name == "robust"
            t = None if adaptive else frozen["arms"][name]
            row, _, m = study.episode(
                "transfer",
                f"{s}-{name}",
                s,
                name,
                t,
                select=(lambda value: panels.MENU[rule.choose(Fraction(value))])
                if adaptive
                else None,
                measure=_quota,
            )
            _same(row["reset"], base["reset"], "unpaired initialization")
            _same(row["rows"][0], base["rows"][0], "unpaired first transition")
            metrics[name].append(m)
            paths[name] = row
        _match(paths["robust"], paths[panels.FIXED[rule.choose(x)]])
    reference = direct["always"]
    unconstrained = _compare(direct, reference, seeds)
    constrained = _compare(metrics, reference, seeds)
    for k, selector in rules.items():
        info = _explain(selector, direct, reference, seeds, readings)
        exact = set(info["no_menu_choice"] + info["exact_selection_failure"])
        _require(exact == set(unconstrained[k]["violations"]), "exact attribution differs")
        _require(
            exact.union(info["additional_at_bounded_error"])
            == set(report["B"]["arms"][k]["bounded_error"]["violations"]),
            "bounded attribution differs",
        )
        unconstrained[k].update(info)
    constrained["robust"].update(_explain(rule, metrics, reference, seeds, readings))

    def rank(r):
        return len(r["violations"]), -r["saving_on_conforming"]

    target = constrained["robust"]
    beats = target["met_rule"] and all(rank(target) < rank(constrained[k]) for k in ORDER[:-1])
    return dict(
        parent_sha256=parent,
        amendment_sha256=CHALLENGE,
        assigned=seeds,
        original=unconstrained,
        conflicts=_witnesses(
            direct, reference, seeds, readings, report["B"]["diagnostic"]["frontier"]
        ),
        quota=constrained,
        quota_cost=study.finish(),
        advantage_at_quota=beats,
        deployment_decision="unresolved",
        scope="same 32 simulated B resets, paired repeats under a three-of-four cap",
    )


def review(folder: Path, *, expected_sha256: str):
    try:
        index, files, pin = _read_bundle(
            folder / "quota.nisayon.zip", schema=SCHEMA, identity_field="protocol_sha256"
        )
        _require(
            pin == expected_sha256 and index["protocol_sha256"] == CHALLENGE,
            "wrong budget archive or amendment",
        )
        saved = decode_json(files.pop("assessment.json"))
        binding = decode_json(files.pop("evidence/parent.json"))
        parent = binding["sha256"]
        _same(binding, {"sha256": parent}, "unexpected parent fields")
        result = assess(folder, files, parent)
        _same(result, saved, "budget comparison differs")
        return result
    except (IndexError, KeyError, TypeError) as exc:
        raise ValueError("incomplete budget record") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        result = review(args.folder, expected_sha256=args.sha256)
    except (OSError, ValueError) as e:
        parser.error(str(e))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
