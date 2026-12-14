"""Compare like assignments, retaining censored tasks and deadline failures."""

import hashlib
from collections import Counter
from pathlib import Path

from examples.qualification.contact_transition.guard_review import SCHEMA as OLD
from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.qualification.bundle import _read_bundle

from .plan import CASES, METHODS, PERIOD

PRIOR = "a5d6f9749203792560db3995cbae68bc469b86548f796b50792df85a3461262d"


def paired_records(trial):
    """Rolling fingerprints of the data available through each pending command."""
    trace = trial["trace"]
    applied = [trial["startup"], False]
    history = hashlib.sha256(canonical_bytes([trace["hashes"]["initial"], trace["rows"][0]]))
    snapshots = []
    misses = []
    prior = 0
    for i, job in enumerate(trial["events"]):
        history.update(
            canonical_bytes([trial["states"][i], job["sensor"], trace["rows"][i + 1], applied])
        )
        snapshots.append(history.digest())
        if job["state"] == "discard":
            misses.append(
                {
                    "tick": i,
                    "duration_ns": job["duration_ns"],
                    "solver_status": job["status"],
                    "would_issue": job["proposed"],
                    "retry": job["retry"] is not None,
                    "prior_refusals": prior,
                }
            )
        applied = [job["torque"], job["release"]]
        prior = 0 if job["source"] is not None else prior + 1
    return snapshots, misses


def compare_clocks(fixed, measured, captures):
    pairs = []
    for i, (before, after) in enumerate(zip(fixed["trials"], measured["trials"], strict=True)):
        original, _ = captures["fixed"][i]
        timed, misses = captures["measured"][i]
        n = misses[0]["tick"] + 1 if misses else len(original)
        require(
            len(original) >= n and len(timed) >= n and original[:n] == timed[:n],
            "different history before first late job",
        )
        if not misses:
            same(before["hashes"], after["hashes"], "clock changed a timely trajectory")
            same(before["task"], after["task"], "timely verdict changed")
        pairs.append(
            {
                "index": i,
                "case": i // 4,
                "method": before["request"]["method"],
                "matched_ticks": n,
                "misses": misses,
                "fixed": before["task"]["outcome"],
                "measured": after["task"]["outcome"],
            }
        )
    return pairs


def reference(folder):
    _, files, sha = _read_bundle(Path(folder) / "guard.nisayon.zip", schema=OLD)
    same(sha, PRIOR, "historical pin")
    values = []
    for i, index in enumerate([3, 4, 8, 9, 4, 5, 6, 7]):
        name = "diagnose" if i < 4 else "refine"
        prefix = f"evidence/{name}/{index:02}."
        req = decode_json(files[prefix + "start.json"])
        req.pop("protocol")
        same(req, CASES[i], "different historical assignment")
        result = decode_json(files[prefix + "result.json"])
        require(not result.get("retry"), "unexpected historical modification")
        values.append(result["trace"]["hashes"])
    return values


def group(study, method):
    return [r for r in study["trials"] if r["request"]["method"] == method]


def summarize(rows):
    totals = Counter()
    for row in rows:
        totals.update(row["cost"])
    return {
        "outcomes": dict(Counter(t["task"]["outcome"] for t in rows)),
        "trials": len(rows),
        "ticks": sum(t["task"]["ticks"] for t in rows),
        "interventions": sum(t["interventions"] for t in rows),
        "peak_ns": max(t["peak_ns"] for t in rows),
        "discarded": sum(len(t["discarded"]) for t in rows),
        "skipped": sum(len(t["skips"]) for t in rows),
        "policy_ns": sum(t["policy_ns"] for t in rows),
        "cost": dict(totals),
    }


def study(fixed, measured, prior):
    same(
        [r["hashes"] for r in group(fixed, "original")],
        reference(prior),
        "historical reproduction failed",
    )
    same(
        fixed["plan"]["bindings"], measured["plan"]["bindings"], "different execution environments"
    )
    results = {}
    for label, block in (("fixed", fixed), ("measured", measured)):
        same(block["plan"]["phase"], label, "wrong comparison block")
        results[label] = {}
        for method in METHODS:
            rows = group(block, method)
            same(
                [{k: r["request"][k] for k in ("name", "condition", "recipe")} for r in rows],
                CASES,
                "comparison mismatch",
            )
            data = summarize(rows)
            data.update(
                noncompletions=[
                    {
                        "case": i,
                        "outcome": r["task"]["outcome"],
                        "violations": r["task"]["violations"],
                        "ticks": r["task"]["ticks"],
                    }
                    for i, r in enumerate(rows)
                    if r["task"]["outcome"] != "supported"
                ],
                overruns=[
                    {"case": i, "misses": r["host_misses"], "busy": r["skips"]}
                    for i, r in enumerate(rows)
                    if r["host_misses"]
                ],
                retries=[{"case": i, **x} for i, r in enumerate(rows) for x in r["retries"]],
            )
            results[label][method] = data
    eligible = []
    for rank, m in enumerate(("last", "immediate", "dense")):
        pair = [results[phase][m] for phase in ("fixed", "measured")]
        # Count measured overruns even where timing did not govern the physics.
        if all(not x["noncompletions"] and not x["overruns"] and not x["skipped"] for x in pair):
            eligible.append((sum(x["interventions"] for x in pair), rank, m))
    return {"arms": results, "winner": min(eligible)[2] if eligible else None}


def counterfactuals(fixed, challenge):
    original = group(fixed, "original")
    last = group(fixed, "last")
    rows = []
    for i, trial in zip((1, 2, 0), challenge["trials"], strict=True):
        require(trial["discarded"], "unexercised late output")
        tick = trial["discarded"][0]
        if i:
            same(tick, last[i]["retries"][0]["tick"], "wrong injected tick")
            same(trial["hashes"], original[i]["hashes"], "late command changed the censored prefix")
            same(trial["end"], "guard", "late command rescued an expired run")
        else:
            same([tick, trial["skips"][:1]], [120, [121]], "missed release not modeled")
        rows.append(
            {
                "case": i,
                "injected_ns": PERIOD + 1,
                "discarded": trial["discarded"],
                "skips": trial["skips"],
                "outcome": trial["task"]["outcome"],
                "ticks": trial["task"]["ticks"],
                "violations": trial["task"]["violations"],
            }
        )
    return rows


def terminal(comparison, report):
    require(comparison["winner"] is not None, "confirmation blocked")
    spec = report["plan"]
    same(
        [spec["winner"], spec["selection"]],
        [comparison["winner"], digest(comparison)],
        "unbound confirmation",
    )
    trials = report["trials"]
    outcomes = []
    for j in range(0, 20, 5):
        root = trials[j]
        for name in ("joint", "software"):
            pair = {
                r["request"]["method"]: r
                for r in trials[j + 1 : j + 5]
                if r["request"]["name"] == name
            }
            old, new = pair["original"], pair[spec["winner"]]
            gain = new["task"]["sustained_m"] - root["task"]["sustained_m"]
            if root["task"]["outcome"] != "supported" or root["host_misses"]:
                decision = "unresolved"
            elif new["task"]["outcome"] != "supported":
                decision = new["task"]["outcome"]
            elif new["host_misses"] or gain < 0.005:
                decision = "rejected"
            else:
                decision = "supported"
            outcomes.append(
                {
                    "condition": root["request"]["condition"],
                    "design": name,
                    "gain_m": gain,
                    "old_task": old["task"]["outcome"],
                    "new_task": new["task"]["outcome"],
                    "decision": decision,
                }
            )
    return outcomes
