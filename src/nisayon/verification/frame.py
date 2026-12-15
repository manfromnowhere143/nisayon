"""Exposed finite-panel comparison, separate from population qualification."""

from __future__ import annotations

import gzip
import math
from collections import defaultdict

from nisayon.engine.io import decode_json, digest, file_digest

from .dependencies import DECLARATIONS, actions
from .rate import _pin, run
from .residual import K, N, coverage, rectify

FACTORS = ("calibration", "timing", "observation", "normalization", "reset")
CHANGES = [f"{factor}-{i}" for factor in FACTORS for i in (1, 2, 3)]
CASES = ["base", "unrelated", *CHANGES]
PIN = "277fd52c7fb3e87e0872065414e3b2a13c1e69e3618e1e74a077defcb26c628f"
DATA = "58dd7a882f1a5eb920bf122146f877560851a0a66a162445f58a81973875c45d"
COST = ("sim_s", "setup_s", "wall_s", "cpu_s")
TOTAL = 120


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def budget(rows):
    return {key: round(math.fsum(row[key] for row in rows), 6) for key in COST}


def read(root, phase):
    check(file_digest(root / "registration.json") == PIN, "registration mismatch")
    registration = decode_json((root / "registration.json").read_bytes())
    seeds = root / "dev-seeds.json"
    check(file_digest(seeds) == registration["development_seed_sha256"], "different reset schedule")
    keys = decode_json(seeds.read_bytes())
    folder = root / phase
    path = folder / "rows.jsonl.gz"
    receipt = decode_json((folder / "receipt.json").read_bytes())
    pin = DATA if phase == "development" else registration["pilot_sha256"]
    check(file_digest(path) == receipt["sha256"] == pin, "archive mismatch")
    check(
        receipt["source"] == "1a0f3bcf6952daa504ba37ea15a536a652e49851dba85b2831d73716a644ecc5"
        and receipt["seeds"] == file_digest(seeds)
        and receipt["policy"] == registration["policy_sha256"]
        and receipt["phase"] == phase
        and receipt["nisayon"] == "0.3.0rc7"
        and receipt["stack"]
        == dict(
            numpy="1.26.4", mujoco="3.2.7", robosuite="1.4.1", robomimic="0.3.0", torch="2.5.1"
        ),
        "capture provenance mismatch",
    )
    indices = range(8) if phase == "pilot" else range(8, 128)
    with gzip.open(path) as f:
        rows = [decode_json(line) for line in f]
    check(len(rows) == receipt["rows"] == len(indices) * len(CASES), "incomplete assignment")
    data = defaultdict(list)
    for (i, name), row in zip(((i, k) for i in indices for k in CASES), rows, strict=True):
        check((row["block"], row["seed"], row["case"]) == (i, keys[i], name), "assignment order")
        data[name].append(row)
        base = data["base"][-1]
        check(
            _pin(row["initial"]) and row["initial"] == base["initial"] and _pin(row["trace"]),
            "unmatched initial state",
        )
        check(
            len(row["heights"]) == 80 and all(math.isfinite(h) for h in row["heights"]),
            "missing heights",
        )
        check(all(0 < row[k] < math.inf for k in COST), "missing cost")
        if name == "unrelated":
            check(
                row["trace"] == base["trace"] and row["heights"] == base["heights"], "null changed"
            )
    return data, dict(rows=len(rows), capture_wall_s=receipt["wall_s"], worker_totals=budget(rows))


def score(row, threshold=0.84):
    y = row["heights"]
    return [
        int(y[-1] > threshold),
        int(max(y[:50]) > 0.84),
        int(max(y) > 0.86),
        int(min(y[-5:]) > 0.84),
    ]


def counts(rows):
    return [sum(col) for col in zip(*rows, strict=True)] if rows else [0] * 4


def verdict(lower, upper, limits):
    if any(x < y for x, y in zip(upper, limits, strict=True)):
        return "reject"
    if all(x >= y for x, y in zip(lower, limits, strict=True)):
        return "accept"
    return "unresolved"


def exhaustive(bits, limits):
    totals = counts(bits)
    return verdict(totals, totals, limits)


def forced(bits, limits):
    # The entire paired reference vector is known before querying candidates.
    for t in range(32, TOTAL + 1):
        totals = counts(bits[:t])
        result = verdict(totals, [x + TOTAL - t for x in totals], limits)
        if result != "unresolved":
            return result, t
    raise ArithmeticError("empty completion set")


def variants():
    for name in CHANGES:
        yield name, "base", name, 0.84, "capture"
        yield name + "-reverse", name, "base", 0.84, "capture"
    for i, z in enumerate((0.842, 0.85, 0.88), 1):
        yield f"scoring-{i}", "base", "base", z, "score"
    yield "unrelated", "base", "unrelated", 0.84, "unaffected"


def disagreements(data):
    return {
        name: [
            sum(
                a[j] != b[j]
                for a, b in zip(
                    map(score, data[left]), [score(x, z) for x in data[right]], strict=True
                )
            )
            for j in range(4)
        ]
        for name, left, right, z, _ in variants()
    }


def rate_path(name, old, new, loss):
    rows = []
    pin = digest([PIN, name, loss])
    for a, b in zip(old, new, strict=True):
        rows.append(dict(block=str(b[0]["block"]), configuration=pin, reference=a, candidate=b[1]))
    return dict(blocks=[row["block"] for row in rows], configuration=pin, loss_pp=loss), rows


def comparison(name, old, new, threshold, actual, mapping, residuals):
    ref = [score(r) for r in old]
    cur = [score(r, threshold) for r in new]
    limits = [108] + [v - 6 for v in counts(ref)[1:]]
    truth = exhaustive(cur, limits)
    control, needed = forced(cur, limits)
    check(control == truth, "invalid deterministic bound")

    def arm(result, n, scored=None):
        return dict(
            decision=result,
            correct=result == truth,
            fresh=n,
            scored=n if scored is None else scored,
            **budget(new[:n]),
        )

    rates = {}
    for loss in (5, 10):
        plan, rows = rate_path(name, ref, list(zip(new, cur, strict=True)), loss)
        rates[str(loss)] = run(plan, rows, replay=True)
    rate = rates["5"]
    details = {}
    previous = ref[32:]
    rescored = [score(x, threshold) for x in old[32:]]
    observed = cur[32:]

    def cached(acquire, rescore):
        pred = observed if acquire else rescored if rescore else previous
        return arm(
            exhaustive(cur[:32] + pred, limits),
            TOTAL if acquire else 32,
            TOTAL if rescore or acquire else 32,
        )

    for declared in DECLARATIONS:
        a1 = cached(declared == "capture", declared != "unaffected")
        routing = mapping[declared]
        a3 = cached(routing["observe"] == "run", routing["score"] == "run")
        pred = rescored if declared == "score" else previous
        shifted = pred[:8] != observed[:8]
        heuristic = (
            arm(truth, TOTAL)
            if shifted
            else arm(exhaustive(cur[:32] + pred, limits), 40, TOTAL if declared == "score" else 40)
        )
        bounds = []
        for x, y in zip(zip(*pred, strict=True), zip(*observed, strict=True), strict=True):
            residuals.add(
                (
                    sum(i < j for i, j in zip(x, y, strict=True)),
                    sum(i > j for i, j in zip(x, y, strict=True)),
                )
            )
            bounds.append(rectify(list(x), list(y[:K])))
        low = [v + b["lower"] for v, b in zip(counts(cur[:32]), bounds, strict=True)]
        high = [v + b["upper"] for v, b in zip(counts(cur[:32]), bounds, strict=True)]
        supported = verdict(low, high, limits)
        # Joint equivalence is an intersection-union check on discordance.
        quiet = all(b["discordance_upper"] * 20 <= N for b in bounds)
        reuse = quiet and supported != "unresolved"
        panel = arm(supported, 32 + K) if reuse else arm(truth, TOTAL)
        joint = panel["decision"] if panel["decision"] == rate["verdict"] else "unresolved"
        arms = {
            "A0": arm(truth, TOTAL),
            "forced": arm(control, needed),
            "A1": a1,
            "A2": None,
            "A3": a3,
            "A4-panel": panel,
            "A4": arm(joint, max(panel["fresh"], rate["blocks"])),
            "A5": heuristic,
            "sequential-only": arm(rate["verdict"], max(32, rate["blocks"])),
        }
        details[declared] = dict(
            arms=arms,
            probe_shift=shifted,
            bounds=bounds,
            quiet=quiet,
            reuse=reuse,
            covered=all(lo <= n <= hi for lo, n, hi in zip(low, counts(cur), high, strict=True)),
        )
    for item in details.values():
        item["changed"] = [
            k
            for k, v in item["arms"].items()
            if v and v["decision"] != details[actual]["arms"][k]["decision"]
        ]
    return dict(
        case=name,
        group=name.split("-")[0],
        actual=actual,
        reference=counts(ref),
        candidate=counts(cur),
        required=limits,
        truth=truth,
        rates=rates,
        medium=any(x - y >= 6 for x, y in zip(counts(ref), counts(cur), strict=True)),
        improved=any(y - x >= 6 for x, y in zip(counts(ref), counts(cur), strict=True)),
        declarations=details,
    )


def group_stats(cases):
    rows = [(c, v["arms"]) for c in cases for v in c["declarations"].values()]
    stats = {}
    for key in rows[0][1]:
        if key == "A2":
            stats[key] = None
            continue
        subset = [(c, a[key]) for c, a in rows]
        correct = sum(r["correct"] for _, r in subset)
        missed = sum(c["truth"] == "reject" and r["decision"] == "accept" for c, r in subset)
        dangerous = [(c, r) for c, r in subset if c["medium"] and c["truth"] == "reject"]
        cost = {k: round(math.fsum(r[k] for _, r in subset), 6) for k in (*COST, "fresh", "scored")}
        stats[key] = dict(
            assignments=len(subset),
            correct=correct,
            unsafe=missed,
            medium_adverse=len(dangerous),
            medium_missed=sum(r["decision"] == "accept" for _, r in dangerous),
            false_block=sum(
                c["truth"] == "accept" and r["decision"] == "reject" for c, r in subset
            ),
            unresolved=sum(r["decision"] == "unresolved" for _, r in subset),
            needless_prefix=sum(r["fresh"] - 32 for c, r in subset if c["actual"] != "capture"),
            totals=cost,
            sim_s_per_correct=cost["sim_s"] / correct if correct else None,
            complete_cost_per_correct=None,
        )
    a = stats["A4"]
    same = a["correct"] == a["assignments"]
    return dict(
        arms=stats,
        G2=20 * a["medium_missed"] <= a["medium_adverse"] if a["medium_adverse"] else None,
        G3=same,
        G4=None,
        G5=None,
        state="NARROWED" if same else "WITHDRAWN",
    )


def evaluate(root):
    import numpy as np

    pilot, p = read(root, "pilot")
    data, d = read(root, "development")
    mapping = actions(root)
    check(mapping == decode_json((root / "sdk.json").read_bytes()), "frozen SDK diverged")
    order = list(range(N, TOTAL)) + np.random.default_rng(1152026).permutation(N).tolist()
    ordered = {key: [values[i] for i in order] for key, values in data.items()}
    residuals = set()
    cases = [
        comparison(name, ordered[left], ordered[right], threshold, label, mapping, residuals)
        for name, left, right, threshold, label in variants()
    ]
    groups = {
        k: group_stats([c for c in cases if c["group"] == k])
        for k in (*FACTORS, "unrelated", "scoring")
    }
    return dict(
        pilot=p,
        development=d,
        pilot_disagreements=disagreements(pilot),
        development_disagreements=disagreements(data),
        order=[i + 8 for i in order],
        coverage=coverage(residuals),
        cases=cases,
        classes=groups,
        overall=group_stats(cases),
    )
