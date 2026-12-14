"""Matched offline comparison on the 19 exposed, verified 2 ms histories."""

import json
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product
from time import perf_counter_ns

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest

from . import balance, extract, plan


def partition(points):
    """Every event and one representative from every open interval."""
    values = sorted(set(points))
    return values + [(a + b) / 2 for a, b in zip(values, values[1:], strict=False)]


@lru_cache(maxsize=32)
def arrangements(width, rate, jitter=0):
    """Independent oracle for this example's two symmetric markers only.

    Sweep the arrangement of offset lines over rate. Changes of ordering
    occur only at crossings. No polygon operations or production clock code.
    """
    dt = 10 * plan.STEP
    dr = Fraction(rate, 10**9)
    lower, upper = 1 - dr, 1 + dr
    times = [t - plan.ORIGIN for t in extract.TIMES]
    lines = {(0, -width), (0, width), (-dt, dt - width), (-dt, dt + width)}
    for x in times:
        for j in (-jitter, jitter):
            for k in range(11):
                lines.add((-x - j, k * plan.STEP))
    rates = {lower, upper}
    for (a, b), (c, d) in combinations(lines, 2):
        if a != c and lower <= (r := Fraction(d - b, a - c)) <= upper:
            rates.add(r)
    options = set()
    for r in partition(rates):
        begin = max(-width, dt * (1 - r) - width)
        end = min(width, dt * (1 - r) + width)
        if begin > end:
            continue
        for offset in partition(y for a, b in lines if begin <= (y := a * r + b) <= end):

            def slot(t, offset=offset, r=r):
                return (t * r + offset) // plan.STEP

            choices = [range(slot(t - jitter), slot(t + jitter) + 1) for t in times]
            options.update(product(*choices))
    return frozenset(options)


def conventional(spec, row, schedules):
    """Enumerate 8-bit words. Inputs already parsed and within the binary family."""
    labels = {sum(1 << k for k in t["lost"]): t["outcome"] for t in spec["labels"]["rows"]}
    if spec["labels"]["context_sha256"] != row["context_sha256"]:
        labels = {}
    readings = [s["effort_uNm"] for s in row["samples"]]
    summaries = {name: v["value"] for name, v in row["moments"].items()}
    explanation = {}
    for word in range(256):
        mask = word << 1
        lost = [i for i in range(1, 9) if mask >> i & 1]
        computed = {
            "count": len(lost),
            "index_sum": sum(lost),
            "index_square_sum": sum(i * i for i in lost),
        }
        if not summaries.items() <= computed.items():
            continue
        for slots in schedules:
            disagreements = sum(
                value is not None and (abs(value) <= spec["tolerance_uNm"]) != bool(mask >> k & 1)
                for value, k in zip(readings, slots, strict=True)
            )
            if disagreements <= spec["max_inversions"]:
                explanation.setdefault(slots, set()).add(mask)
    classes = {labels.get(m) for values in explanation.values() for m in values}
    outcome = "invalid" if not classes else "unresolved"
    if classes in ({"supported"}, {"rejected"}):
        outcome = next(iter(classes))
    return outcome, explanation


def matches(report, reference):
    outcome, expected = reference
    same(report["outcome"], outcome, "monitor decision")
    masks = {tuple(s["slots"]): set(s["masks"]) for s in report["alignments"]}
    require(masks == expected, "alignment or history disagreement")
    members = {sum(1 << i for i in c["lost"]) for c in report["compatible"]}
    require(members == set().union(*expected.values()), "compatible mask disagreement")


def quality(truth, decisions):
    pairs = tuple(zip(truth, decisions, strict=True))
    scores = Counter(decisions)
    return {
        "n": len(pairs),
        **{k: scores[k] for k in ("supported", "rejected", "unresolved", "invalid")},
        "false_support": pairs.count(("rejected", "supported")),
        "false_rejection": pairs.count(("supported", "rejected")),
        "missed_completions": sum(a == "supported" and b != "supported" for a, b in pairs),
        "unresolved_falls": pairs.count(("rejected", "unresolved")),
    }


def measure(spec, rows, width=0, rate=100000, *, historical=False, keep=range(1, 9), flip=False):
    contract = dict(spec, clock=extract.markers(width, rate), max_inversions=int(flip))
    start = perf_counter_ns()
    captures = [extract.select(r, keep, historical=historical) for r in rows]
    if flip:
        for row in captures:
            sample = row["samples"][1]
            sample["effort_uNm"] = 0 if sample["effort_uNm"] else spec["reference_uNm"]
            row["origin"] = "synthetic"
    prepared = perf_counter_ns()
    # Charge both methods for deriving their own clock sets. Reuse the
    # conventional schedule across these equally timed records.
    arrangements.cache_clear()
    clocks = arrangements(width, rate)
    expected = [conventional(contract, r, clocks) for r in captures]
    checked = perf_counter_ns()
    actual = [extract.assess(contract, r) for r in captures]
    done = perf_counter_ns()
    for result, ref in zip(actual, expected, strict=True):
        matches(result, ref)
    truth = [t["outcome"] for t in spec["labels"]["rows"]]
    decisions = [r["outcome"] for r in actual]
    result = {
        "quality": quality(truth, decisions),
        "decisions": decisions,
        "slots": list(keep),
        "historical": historical,
        "width_ns": width,
        "rate_ppb": rate,
        "schedules": len(clocks),
        "inversions": int(flip),
        "compatible_counts": [len(r["compatible"]) for r in actual],
        "contract_bytes": len(canonical_bytes(contract)),
        "capture_bytes": sum(len(canonical_bytes(r)) for r in captures),
        "report_bytes": sum(len(canonical_bytes(r)) for r in actual),
    }
    return result, {
        "prepare": prepared - start,
        "conventional": checked - prepared,
        "review": done - checked,
    }


def marginal_control(spec, rows):
    # At ±2 ms compare allowing each sample its own clock. No invented
    # labels. Check all 256 words even if the first unknown already matters.
    cells = arrangements(2_000_000, 100000)
    possible = [set(items) for items in zip(*cells, strict=True)]
    labels = {tuple(row["lost"]): row["outcome"] for row in spec["labels"]["rows"]}
    counts = []
    decisions = []
    for row in rows:
        values = [s["effort_uNm"] == 0 for s in row["samples"]]
        words = [
            tuple(k for k in range(1, 9) if (m << 1) >> k & 1)
            for m in range(256)
            if all(
                any(bool((m << 1) >> k & 1) == value for k in options)
                for options, value in zip(possible, values, strict=True)
            )
        ]
        counts.append(len(words))
        classes = {labels.get(h) for h in words}
        decisions.append(
            next(iter(classes)) if classes in ({"supported"}, {"rejected"}) else "unresolved"
        )
    return {"counts": counts, "quality": quality(list(labels.values()), decisions)}


def supplementary(spec, rows, controls):
    result = {}
    for channel, field in (("joint_drive", "direct_uNm"), ("force_balance", "balance_uNm")):
        verdicts = []
        for trial in controls["trials"]:
            row = extract.select(rows[0], historical=False)
            row.update(source_sha256=balance.PIN, channel=channel)
            for i, sample in enumerate(row["samples"], 1):
                sample["effort_uNm"] = trial["signals"][field][i]
            assessed = extract.assess(dict(spec, channel=channel), row)
            verdicts.append(assessed["outcome"])
            blocked = extract.assess(
                dict(spec, channel=channel), dict(row, availability="shared_failure")
            )
            same(blocked["reasons"], ["shared_failure"], "lost common source")
        same(
            verdicts,
            ["supported"] + ["unresolved"] * 8 + ["rejected", "supported"],
            "supplementary controls",
        )
        result[channel] = verdicts
    return result


def schedule(spec, row, width):
    """Check the proposed extra measurement against every possible complete record."""
    contract = dict(spec, clock=extract.markers(width))
    coarse = extract.select(row)
    report = extract.assess(contract, coarse)
    same(report["reasons"], ["opposed_outcomes"], "expected two opposed labels")
    worlds = arrangements(width, 100000)

    def signatures(lost):
        return {tuple(k in lost for k in slots) for slots in worlds}

    a, b = [signatures(lost) for lost in report["witness"].values()]
    decision = report["same_clock"]
    if a & b:
        word = tuple(decision["common_loss_readings"])
        require(word in a & b, "invalid clock collision")
        collision = deepcopy(coarse)
        collision["origin"] = "synthetic"
        for sample, loss in zip(collision["samples"], word, strict=True):
            sample["effort_uNm"] = 0 if loss else spec["reference_uNm"]
        proof = extract.assess(contract, collision)
        same(proof["witness"], report["witness"], "the complete record must still be ambiguous")
        return {"recommendation": decision, "clocks": proof["alignments"]}
    alternatives = [
        t for i, t in enumerate(extract.TIMES) if {v[i] for v in a}.isdisjoint(v[i] for v in b)
    ]
    same(decision["additional_sample_ns"], [min(alternatives)], "minimum extra sample")
    return {"recommendation": decision, "all_single_sample_solutions_ns": alternatives}


def compare():
    start = perf_counter_ns()
    spec, rows = extract.source()
    reference = perf_counter_ns()
    controls = balance.read(balance.FOLDER / "balance.nisayon.zip", balance.PIN)
    supplement = perf_counter_ns()
    frames = {}
    timings = {}
    cases = {
        "coarse": dict(historical=True, keep=()),
        "coarse_plus_2": dict(historical=True, keep=(2,)),
        "just_below": dict(historical=True, keep=(2,), width=999999),
        "equality": dict(historical=True, keep=(2,), width=1000000),
        "ordered": {},
        "erase_2": dict(keep=(1, 3, 4, 5, 6, 7, 8)),
        "invert_2": dict(flip=True),
        "ordered_1ms": dict(width=1000000),
        "above_boundary": dict(width=1000001),
        "ordered_2ms": dict(width=2000000),
        "offset_only": dict(width=2000000, rate=0),
    }
    for name, args in cases.items():
        frames[name], timings[name] = measure(spec, rows, **args)
    examples = extract.demo(spec, rows, controls)
    synthetic = deepcopy(spec)
    synthetic["labels"]["context_sha256"] = digest("other solver")
    for name, contract in (
        ("invalid", spec),
        ("missing", spec),
        ("complete", synthetic),
        ("ambiguous", spec),
    ):
        row = examples["captures"][name]
        matches(extract.assess(contract, row), conventional(contract, row, arrangements(0, 100000)))
    return {
        "reference": extract.REFERENCE,
        "supplement": balance.PIN,
        "truth": [r["outcome"] for r in spec["labels"]["rows"]],
        "frames": frames,
        "same_clock": {
            str(i): {
                str(w): schedule(spec, rows[i], w) for w in (0, 999999, 1000000, 1000001, 2000000)
            }
            for i in (15, 17)
        },
        "marginal_2ms": marginal_control(spec, rows),
        "additional_controls": supplementary(spec, rows, controls),
        "elapsed_ns": {
            "historical_read": reference - start,
            "supplementary_read": supplement - reference,
            **timings,
        },
    }


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, allow_nan=False))
