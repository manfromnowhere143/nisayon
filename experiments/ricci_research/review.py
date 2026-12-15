"""Recompute finite comparisons on the retained development evidence."""

import gzip
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path

from nisayon.engine.io import decode_json, digest, file_digest

from . import finger, pair, panel
from .assess import finger_results, palm_results
from .branches import CUTS, difference
from .g1 import SCENARIOS
from .recovery import WINDOW, forced_stop
from .session import Session

INDEX_SHA256 = "c3b3200fee473182350836030fc4d2878d45ddd428ff30417692a51a3958fc44"
EVIDENCE = Path(__file__).with_name("evidence")


def checked(path, pin):
    data = path.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError(f"digest mismatch for {path.name}")
    return data


def load():
    index = decode_json(checked(EVIDENCE / "index.json", INDEX_SHA256))
    for name, pin in index["sources"].items():
        if file_digest(EVIDENCE.parent / name) != pin:
            raise ValueError(f"producer changed in {name}")
    packets = {}
    for name, pin in index["files"].items():
        data = checked(EVIDENCE / name, pin)
        packets[name] = gzip.decompress(data) if name.endswith(".gz") else data
    return packets


def _g1(packets, resume):
    runs = decode_json(packets["g1.json"])
    facts = {}
    for name, run in zip(SCENARIOS, runs, strict=True):
        trace = decode_json(packets[f"{name}.trace.json.gz"])
        inputs = packets[f"{name}.inputs.json.gz"]
        rows = trace["timeline"]
        if (
            run["scenario"] != name
            or len(rows) != run["compared_releases"]
            or len(rows) != len(decode_json(inputs)["frames"])
            or rows[-1]["policy_prefix"] != run["prefix_sha256"]
            or trace["outcome"]
            != {"execution_end": run["execution_end"], **run["replay"]["evaluation"]}
        ):
            raise ValueError("inconsistent native and controller records")
        if resume:
            session = Session.resume(inputs, expected_pin=run["prefix_sha256"])
            if session.state() != run["terminal_state"]:
                raise ValueError("terminal state mismatch")
        facts[name] = {
            "releases": len(rows),
            "end": run["execution_end"],
            "completed": trace["outcome"]["completed"],
        }
    return facts


def _branches(packets):
    records = decode_json(packets["branches.json"])["runs"]
    cuts = [(name, t) for name in SCENARIOS for t in CUTS[name]]
    matched = 0
    for (name, t), r in zip(cuts, records, strict=True):
        if r["scenario"] != name or t != r["tick"]:
            raise ValueError("wrong continuation")
        parent = decode_json(packets[f"{name}.trace.json.gz"])
        child = decode_json(packets[f"{name}-{t}.trace.json.gz"])
        recipe = packets[f"{name}-{t}.checkpoint.json"]
        if (
            sha256(recipe).hexdigest() != r["checkpoint_sha256"]
            or digest(parent) != r["reference_sha256"]
            or digest(child) != r["changed_sha256"]
            or digest(parent["timeline"][:t]) != decode_json(recipe)["history"]
            or difference(parent["timeline"], child["timeline"], t) != r["first_different_interval"]
            or child["outcome"] != r["changed_outcome"]
        ):
            raise ValueError("continuation identity mismatch")
        for path, (origin, treatment) in zip(
            r["paths"], product(("live", "recovered"), ("unchanged", "changed")), strict=True
        ):
            target = parent if treatment == "unchanged" else child
            if (
                (path["origin"], path["treatment"]) != (origin, treatment)
                or path["whole_run_sha256"] != digest(target)
                or path["suffix_releases"] != len(target["timeline"]) - t
            ):
                raise ValueError("continuation mismatch")
            matched += 1
    return matched


def _recovery(packets):
    study = decode_json(packets["recovery.json"])
    rows = study["assignments"]
    first = min(len(r["timely"]) for r in rows if r["outcome"]["completed"])
    expected = [list(t) for k in range(first + 1) for t in combinations(WINDOW, k)]
    if expected != [r["timely"] for r in rows]:
        raise ValueError("timing search incomplete")
    nominal = decode_json(packets["nominal.trace.json.gz"])
    original = decode_json(packets["deadline.trace.json.gz"])
    if (
        digest([r["physics"] for r in nominal["timeline"]]) != study["all_timely"]["motion_sha256"]
        or digest(original["timeline"]) != rows[0]["timeline_sha256"]
        or sha256(packets["deadline-225.checkpoint.json"]).hexdigest() != study["boundary_sha256"]
    ):
        raise ValueError("timing controls differ")
    for row in rows:
        if forced_stop(row["timely"]) and (
            row["releases"] > 231 or not row["outcome"]["censored"] or row["outcome"]["completed"]
        ):
            raise ValueError("exhaustion bound contradicted")
    for flag, repeat in zip((True, False), study["fresh"], strict=True):
        selected = next(
            r for r in rows if len(r["timely"]) == first and r["outcome"]["completed"] is flag
        )
        if any(selected[k] != repeat[k] for k in ("timely", "timeline_sha256")):
            raise ValueError("repeat differs")
    return {
        "minimum": first,
        "tried": len(rows),
        "completed": [r["timely"] for r in rows if r["outcome"]["completed"]],
    }


def _contacts(packets, simulate):
    rows = decode_json(packets["finger.json.gz"])["rows"]
    fingers = finger_results(rows)
    if simulate:
        for case, row in zip(finger.assignments(), rows, strict=True):
            if digest(finger.acquire(case)) != digest(row):
                raise ValueError(f"finger replay mismatch at {case}")
    palms = {}
    for name in decode_json(packets["cost.json"]):
        if name == "finger":
            continue
        packet = decode_json(packets[name + ".json.gz"])
        gains, support = packet["controller"], packet["support"]
        if f"{gains}-{support}" != name:
            raise ValueError("support assignment mismatch")
        if (
            gains == "original"
            and packet["records"] != decode_json(packets["first-failure.json.gz"])["records"]
        ):
            raise ValueError("original failures changed")
        palms[name] = palm_results(packet)
        if simulate:
            for c, r in zip(panel.cases(support), packet["records"], strict=True):
                measured = pair.score(c, *pair.simulate(c, gains, support=support), support=support)
                if digest(measured) != digest(r):
                    raise ValueError(f"support replay mismatch at {name} {c}")
    return fingers, palms


def review(*, resume=False, simulate=False):
    packets = load()
    fingers, palms = _contacts(packets, simulate)
    return {
        "g1": _g1(packets, resume),
        "matched_branches": _branches(packets),
        "recovery": _recovery(packets),
        "finger": fingers,
        "palms": palms,
        "new_policy_replay": resume,
        "new_contact_simulation": simulate,
        "scope": "exposed simulations only",
        "deployment": "unresolved",
    }
