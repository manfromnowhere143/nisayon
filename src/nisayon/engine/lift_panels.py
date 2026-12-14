"""Data-only review of a published one-reading Lift rule and its frozen successors."""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from fractions import Fraction
from pathlib import Path

from nisayon.qualification.bundle import _materialize, _read_bundle

from .assets import POLICY_SHA256
from .io import decode_json
from .lift_receipts import check_assignment, check_history, paired_results
from .lift_regions import SOURCES, _match, _pin, _require, _same, _Study
from .reading_policy import Case, Rule, evaluate, frontier, optimize

SCHEMA = "nisayon.lift_threshold.panels.v1"
PLAN = "20120af1991fbe216657009e469e295c1e7670632d49ee7bd333dbf45be8bf8d"
PRIOR = "cd8ad0d072a398195e8f611555d0db11fb81119feb271c85b80ae4921bf2512e"
LOCK = "0e2aecaba196a1932ca05e3d9a5bdf7a322d59595ddf7738a414bab1e6d57c2a"
INPUTS = {**SOURCES, "lock": LOCK}
MENU = (0.0, 0.023789018392562866, 0.03125, 0.04645225405693054, 2.0)
FIXED = ("zero", "intermediate", "grid", "previous", "maximum")
ERROR = Fraction(12526887, 536870912)
CENTER = Fraction(0.2065664827823639)
PUBLISHED = Rule((CENTER - 2 * ERROR, CENTER + 2 * ERROR), (0, 1, 0), (False, True))


def seeds(panel):
    _require(panel in ("A", "B"), "unknown Lift panel")
    return [
        int.from_bytes(
            hashlib.sha256(f"nisayon-lift-transfer-v1/{panel}/{i}".encode()).digest()[:4], "big"
        )
        for i in range(32)
    ]


def _rule_bytes(rule):
    return {
        "cuts": [str(z) for z in rule.cuts],
        "indices": list(rule.actions),
        "right_on_tie": list(rule.right_on_tie),
    }


def schedules(rules):
    return {
        "always": None,
        **dict(zip(FIXED, MENU, strict=True)),
        **{k: _rule_bytes(rule) for k, rule in rules.items()},
    }


def fit(rows):
    """Nearest and robust rules trained only from the five fixed arms."""
    closest, _ = optimize(rows, Fraction(0))
    robust, _ = optimize(rows, ERROR)
    return {"published": PUBLISHED, "nearest": closest, "robust": robust}


def _panel(data, panel, frozen, rules, parent):
    assigned = seeds(panel)
    arms = schedules(rules)
    _same(frozen["id"], "lift-sender-" + panel, "wrong panel")
    _same(frozen["schema"], "nisayon.development.frozen-suite.v1", "wrong suite")
    _same(frozen["asset"], {"sha256": POLICY_SHA256}, "wrong policy")
    _same(frozen["protocol_sha256"], PLAN, "wrong protocol")
    _same(frozen["primary_sha256"], parent, "wrong training archive")
    _same(frozen["condition_seeds"], {"transfer": assigned}, "substituted conditions")
    _same(frozen["arms"], arms, "changed training result or sender")
    _same(frozen["order"], list(arms), "changed order")
    for key in ("writer_sha256", "policy_code", "review_code", "original_context"):
        _pin(frozen[key])
    frozen_pin = hashlib.sha256(data["frozen.json"]).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        _materialize(data, root)
        first = check_assignment(root, data, frozen, frozen_pin, PLAN, "observed_senders")
    if first:
        check_history(data, frozen, assigned)
        history = decode_json(data["history.json"])
        if panel == "B":
            _require(set(seeds("A")) <= set(history["seeds"]), "missing panel A consumption")
    study = _Study(
        {
            "evidence/" + k: v
            for k, v in data.items()
            if k == "identity.json" or k.startswith("transfer/")
        },
        sources=INPUTS,
    )
    if first:
        _same(study.context, frozen["original_context"], "runtime changed after enrollment")
    study.phase("transfer")
    table = []
    metrics = {key: [] for key in arms}
    order = list(arms)
    baseline_resets = set()
    for i, s in enumerate(assigned):
        paths = {}
        for j in range(len(arms)):
            arm = order[(i + j) % len(arms)]
            select = None
            if arm in rules:

                def select(x, rule=rules[arm]):
                    return MENU[rule.choose(Fraction(x))]

            row, _, m = study.episode(
                "transfer", f"{s}-{arm}", s, arm, None if arm in rules else arms[arm], select=select
            )
            paths[arm] = row
            metrics[arm].append(m)
        base = paths["always"]
        _require(base["reset"] not in baseline_resets, "repeated observed reset")
        baseline_resets.add(base["reset"])
        for row in paths.values():
            _same(base["rows"][0], row["rows"][0], "first step differs")
        x = Fraction(base["rows"][0][0][0])
        for name, rule in rules.items():
            _match(paths[name], paths[FIXED[rule.choose(x)]])
        reference = metrics["always"][-1]
        fixed = [metrics[k][-1] for k in FIXED]
        table.append(
            Case(
                x,
                reference["updates"],
                tuple(r["updates"] for r in fixed),
                tuple(
                    r["completed"]
                    and r["calls"] <= reference["calls"]
                    and r["updates"] <= reference["updates"]
                    for r in fixed
                ),
            )
        )
    cost = study.finish()
    reports = {k: paired_results(v, metrics["always"], assigned) for k, v in metrics.items()}
    return (
        table,
        baseline_resets,
        dict(
            panel=panel,
            protocol_sha256=PLAN,
            frozen_sha256=frozen_pin,
            parent_sha256=parent,
            context=study.context,
            prospective=first,
            assigned=assigned,
            arms=reports,
            cost=cost,
        ),
    )


def assess(files, panel, parent, rules):
    data = {k.removeprefix("evidence/"): v for k, v in files.items()}
    frozen = decode_json(data["frozen.json"])
    table, resets, report = _panel(data, panel, frozen, rules, parent)
    assigned = seeds(panel)

    def score(rule, error):
        result = evaluate(table, rule, error)
        return dict(
            violations=[assigned[i] for i in result.violations],
            guaranteed_saving_on_conforming=result.saving,
            qualifies=result.qualifies,
        )

    for name, rule in rules.items():
        nominal = score(rule, Fraction(0))
        _same(nominal["qualifies"], report["arms"][name]["met_rule"], "nominal disagreement")
        report["arms"][name]["zero_error"] = nominal
        report["arms"][name]["bounded_error"] = score(rule, ERROR)
    selector, _ = optimize(table, ERROR)
    report["diagnostic"] = {
        "scope": "complete fixed menu on this exposed table only",
        "design_radius": str(ERROR),
        "at_design_radius": score(selector, ERROR),
        "infeasible_even_with_identity": [
            s for s, r in zip(assigned, table, strict=True) if not any(r.eligible)
        ],
        "frontier": [
            {"radius": str(e), "violations": v, "saving": c} for e, v, c in frontier(table)
        ],
    }
    report["deployment_decision"] = "unresolved"
    return report, table, resets


def load(path, expected):
    index, files, sha = _read_bundle(path, schema=SCHEMA, identity_field="protocol_sha256")
    _require(expected == sha and index["protocol_sha256"] == PLAN, "wrong panel evidence")
    saved = decode_json(files.pop("assessment.json"))
    return files, saved


def training(folder, expected):
    files, saved = load(folder / "A.nisayon.zip", expected)
    report, table, resets = assess(files, "A", PRIOR, {"published": PUBLISHED})
    _same(report, saved, "panel A report mismatch")
    return report, table, resets


def review(folder, *, expected_sha256):
    """Reconstruct both panels from B's external pin, A's primitive trials and the frozen design."""
    try:
        files, saved = load(folder / "B.nisayon.zip", expected_sha256)
        b = decode_json(files["evidence/frozen.json"])
        parent = b["primary_sha256"]
        a, table, resets = training(folder, parent)
        _require(a["prospective"], "the fitting panel must be the original")
        rules = fit(table)
        result, _, reached = assess(files, "B", parent, rules)
        _require(not resets.intersection(reached), "training and test reset overlap")
        if result["prospective"]:
            _same(result["context"], a["context"], "changed prospective runtime")
        _same(result, saved, "panel B report mismatch")
        return {
            "A": a,
            "B": result,
            "rules": {k: _rule_bytes(r) for k, r in rules.items()},
            "scope": "finite simulated panel, uncertainty in the selector copy only",
            "deployment_decision": "unresolved",
        }
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("malformed panel") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        report = review(args.folder, expected_sha256=args.sha256)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
