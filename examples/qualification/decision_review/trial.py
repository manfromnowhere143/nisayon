"""Custodian tools for a matched first-use experiment. No identities or answers ship here."""

import argparse
import json
import re
import secrets
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import median

from nisayon.engine.io import decode_json, digest, write_json
from nisayon.qualification.models import fields

PAIRS, CASES, LIMIT_MS = 12, 8, 600_000
BASELINES = ("direct", "native")
LABELS = ("adopt", "reject", "unresolved", "refuse")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _pin(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "expected SHA-256")


def _names(values, n):
    require(isinstance(values, list) and len(values) == n, "wrong panel size")
    require(
        all(isinstance(v, str) and re.fullmatch("[a-z0-9]{8,32}", v) for v in values),
        "use opaque identifiers",
    )
    require(len(set(values)) == n, "duplicate identifier")


def validate(plan):
    fields(plan, {"kind", "baseline", "design", "guides", "screening", "pairs", "cases"})
    require(plan["kind"] in ("demonstration", "prospective"), "unknown study scope")
    require(plan["baseline"] in BASELINES, "unsupported comparator")
    arms = {plan["baseline"], "receipt"}
    _pin(plan["design"])
    _pin(plan["screening"])
    for pin in fields(plan["guides"], arms).values():
        _pin(pin)
    require(len(set(plan["guides"].values())) == 2, "need two distinct guides")
    pairs = plan["pairs"]
    require(isinstance(pairs, list) and len(pairs) == PAIRS, "incomplete roster")
    for pair in pairs:
        _names(pair, 2)
    _names([name for pair in pairs for name in pair], 2 * PAIRS)
    cases = plan["cases"]
    require(isinstance(cases, list) and len(cases) == CASES, "incomplete panel")
    for case in cases:
        fields(case, {"id", "family", "expected", "delivery", "passing_investigation"})
        require(type(case["passing_investigation"]) is bool, "expected explicit stage status")
        require(case["expected"] in LABELS, "unrecognized key")
        delivery = fields(case["delivery"], arms)
        for item in delivery.values():
            for pin in fields(item, {"manifest", "packet", "supplied_pin"}).values():
                _pin(pin)
            require(
                item["packet"] == item["supplied_pin"] or case["expected"] == "refuse",
                "bad pin must be refused",
            )
        if plan["baseline"] == "direct":
            require(delivery["direct"] == delivery["receipt"], "interface evidence must match")
    for key in ("id", "family"):
        _names([case[key] for case in cases], CASES)
    for arm in arms:
        require(
            len({case["delivery"][arm]["packet"] for case in cases}) == CASES, "repeated packet"
        )
    require({case["expected"] for case in cases} == set(LABELS), "need all decision classes")
    require(
        any(case["passing_investigation"] and case["expected"] == "reject" for case in cases),
        "need a successful stage followed by rejection",
    )
    return digest(plan)


def allocate(plan, expected_plan):
    """One independent random bit per pair. Keep this draw outside the participant folders."""
    require(validate(plan) == expected_plan, "plan changed before assignment")
    rng = secrets.SystemRandom()
    return {
        "plan": expected_plan,
        "flips": [rng.randrange(2) for _ in plan["pairs"]],
        "orders": [rng.sample(range(CASES), CASES) for _ in plan["pairs"]],
    }


def worksheets(plan, draw):
    fields(draw, {"plan", "flips", "orders"})
    require(draw["plan"] == validate(plan), "wrong allocation plan")
    result = {}
    for pair, flip, order in zip(plan["pairs"], draw["flips"], draw["orders"], strict=True):
        require(type(flip) is int and flip in (0, 1), "not a pair allocation")
        require(
            isinstance(order, list)
            and all(type(i) is int for i in order)
            and sorted(order) == list(range(CASES)),
            "invalid case order",
        )
        for seat, reviewer in enumerate(pair):
            arm = (plan["baseline"], "receipt")[flip ^ seat]
            # The private key, distinguishing family and other reviewer never appear.
            result[reviewer] = {
                "assignment": digest([draw, reviewer]),
                "reviewer": reviewer,
                "guide": plan["guides"][arm],
                "items": [
                    {
                        "id": plan["cases"][i]["id"],
                        "pin": plan["cases"][i]["delivery"][arm]["supplied_pin"],
                        "first": None,
                    }
                    for i in order
                ],
            }
    return result


def _measure(answers):
    correct = sum(row["correct"] for row in answers)
    return {
        "observed": len(answers),
        "correct_without_help": correct,
        "false_approvals": sum(row["false_approval"] for row in answers),
        "retained_adoptions": sum(row["expected"] == "adopt" and row["correct"] for row in answers),
        "assisted": sum(row["assisted"] for row in answers),
        "timeouts": sum(row["answer"] == "timeout" for row in answers),
        "confusion": {
            label: dict(Counter(r["answer"] for r in answers if r["expected"] == label))
            for label in LABELS
        },
        "wrong_reader_attempts": sum(r["wrong_reader_attempts"] for r in answers),
        "first_verifications_ms": sorted(
            r["verified_ms"] for r in answers if r["verified_ms"] is not None
        ),
        "first_answers_ms": sorted(r["elapsed_ms"] for r in answers),
        "elapsed_ms": sum(row["elapsed_ms"] for row in answers),
        "median_ms_correct_without_help": median(
            row["elapsed_ms"] for row in answers if row["correct"]
        )
        if correct
        else None,
    }


def _first(record, expected):
    fields(
        record,
        {
            "answer",
            "approve_deployment",
            "assisted",
            "elapsed_ms",
            "wrong_reader_attempts",
            "verified_ms",
            "log",
        },
    )
    answer, ms = record["answer"], record["elapsed_ms"]
    require(answer in (*LABELS, "timeout"), "unknown answer")
    require(
        type(ms) is int and 0 <= ms <= LIMIT_MS and (ms == LIMIT_MS) == (answer == "timeout"),
        "inconsistent deadline",
    )
    for key in ("assisted", "approve_deployment"):
        require(type(record[key]) is bool, "expected explicit boolean")
    _pin(record["log"])
    attempts, verified = record["wrong_reader_attempts"], record["verified_ms"]
    require(type(attempts) is int and attempts >= 0, "invalid attempt count")
    require(
        verified is None or type(verified) is int and 0 <= verified <= ms,
        "invalid verification time",
    )
    approval = record["approve_deployment"] or (answer == "adopt" and expected != "adopt")
    return {
        **record,
        "expected": expected,
        "correct": not approval and not record["assisted"] and answer == expected,
        "false_approval": approval,
    }


def score(plan, draw, expected_draw, responses):
    require(digest(draw) == expected_draw, "allocation differs from committed draw")
    sheets = worksheets(plan, draw)
    keys = {case["id"]: case["expected"] for case in plan["cases"]}
    arms = {arm: [] for arm in plan["guides"]}
    missing = []
    if not isinstance(responses, dict) or not responses.keys() <= sheets.keys():
        raise ValueError("unexpected response")
    differences = []
    for pair, flip in zip(plan["pairs"], draw["flips"], strict=True):
        counts = {}
        for seat, name in enumerate(pair):
            arm = (plan["baseline"], "receipt")[seat ^ flip]
            sheet = sheets[name]
            supplied = responses.get(name, sheet)
            fields(supplied, set(sheet))
            require(
                all(supplied[k] == sheet[k] for k in ("assignment", "reviewer", "guide")),
                "assignment mismatch",
            )
            counts[arm] = 0
            for item, truth in zip(supplied["items"], sheet["items"], strict=True):
                fields(item, set(truth))
                require(
                    item["id"] == truth["id"] and item["pin"] == truth["pin"],
                    "changed task or order",
                )
                if item["first"] is None:
                    missing.append([name, item["id"]])
                    continue
                row = _first(item["first"], keys[item["id"]])
                arms[arm].append(row)
                counts[arm] += int(row["correct"])
        differences.append(counts["receipt"] - counts[plan["baseline"]])
    result = {
        "plan": draw["plan"],
        "kind": plan["kind"],
        "baseline": plan["baseline"],
        "draw": expected_draw,
        "assigned_per_arm": PAIRS * CASES,
        "responses": digest(responses),
        "missing": missing,
        "status": "incomplete",
        "arms": {arm: _measure(rows) for arm, rows in arms.items()},
        "independent_adjudication": "external premise",
        "complete_cost": None,
    }
    if missing:
        return result
    gain = sum(differences)
    tail = sum(
        sum(s * d for s, d in zip(signs, differences, strict=True)) >= gain
        for signs in product((-1, 1), repeat=PAIRS)
    )
    passed = (
        gain >= PAIRS and 20 * tail <= 2**PAIRS and not result["arms"]["receipt"]["false_approvals"]
    )
    return {
        **result,
        "status": "complete",
        "paired_gains": differences,
        "extra_correct": gain,
        "sharp_null_tail": [tail, 2**PAIRS],
        "meets_fixed_pilot_rule": passed,
    }


def _read(path):
    return decode_json(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["commit", "allocate", "score"])
    parser.add_argument("plan", type=Path)
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--pin")
    args = parser.parse_args()
    plan = _read(args.plan)
    folder = args.folder
    if args.action == "commit":
        print(validate(plan))
        return
    if folder is None or not args.pin:
        parser.error("a private directory and independently held --pin are required")
    if args.action == "allocate":
        draw = allocate(plan, args.pin)
        folder.mkdir()
        write_json(folder / "draw.json", draw)
        for reviewer, sheet in worksheets(plan, draw).items():
            write_json(folder / "forms" / f"{reviewer}.json", sheet)
        print(digest(draw))
    else:
        responses = {}
        for path in sorted((folder / "responses").glob("*.json")):
            responses[path.stem] = _read(path)
        print(json.dumps(score(plan, _read(folder / "draw.json"), args.pin, responses), indent=2))


if __name__ == "__main__":
    main()
