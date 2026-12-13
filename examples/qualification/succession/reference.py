"""Conventional paired assessment. No engine, simulation, NumPy or handler imports."""

from __future__ import annotations

import hashlib
import json
import math
from fractions import Fraction


def sha(value):
    raw = json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def observe(raw, config, velocity, template):
    initial = list(template)
    initial[3] = velocity / 1000
    check(raw["initial"] == initial and raw["warnings"] == 0, "reset or simulator warning")
    samples = raw["rows"]
    check(len(samples) == raw["steps"] == 500 and abs(raw["end_s"] - 0.5) < 1e-12, "coverage")
    x = [0.0] + [s[0] for s in samples]
    v = [velocity / 1000] + [s[1] for s in samples]
    for t, (_, speed, command, applied, acc, contact) in enumerate(samples):
        tick = t - t % config["hold_ms"]
        feedback = config["kp"] * (0.1 - x[tick]) - config["kd"] * v[tick]
        check(applied == command == min(max(feedback, -6.0), 6.0), "held force")
        check(math.isclose(0.4 * acc, contact + applied, rel_tol=0, abs_tol=1e-7), "force balance")
        check(abs(speed - v[t] - acc / 1000) < 1e-12, "velocity integration")
        if x[t + 1] is None and t == 499:
            return None
        check(abs(x[t + 1] - x[t] - speed / 1000) < 1e-14, "position integration")
    return {
        "error_m": abs(x[-1] - 0.1),
        "rest_m_s": abs(v[-1]),
        "peak_m_s": max(map(abs, v[1:])),
        "overshoot_m": max(0.0, max(x) - 0.1),
    }


def assess(frame):
    """Recompute every assigned observation and compare to both references."""
    roles = ("root", "parent", "candidate")
    named = frame["velocities"]
    results = []
    failures = []
    unavailable = False
    check(len(frame["trials"]) == len(named) * 3 and len(set(named)) == len(named), "denominator")
    for i, v in enumerate(named):
        scores = []
        copies = {}
        for j, role in enumerate(roles):
            item = frame["trials"][3 * i + j]
            config = frame["configs"][role]
            check((item["mm_s"], item["role"], item["config"]) == (v, role, config), "assignment")
            raw = item["trace"]
            code, measurement = sha(config), sha(raw)
            check(copies.setdefault(code, measurement) == measurement, "restoration")
            score = observe(raw, config, v, frame["bindings"]["reset"])
            scores.append(score)
            results.append(
                {"velocity": v, "role": role, "metrics": score, "trajectory": measurement}
            )
            if score is None:
                unavailable = True
                continue
            for key, denom in (("error_m", 100), ("rest_m_s", 1000), ("overshoot_m", 200)):
                if Fraction(score[key]) > Fraction(1, denom):
                    failures.append([v, role, key])
            if scores[0] and Fraction(score["peak_m_s"]) > Fraction(
                scores[0]["peak_m_s"]
            ) + Fraction(7, 50):
                failures.append([v, role, "root_peak"])
        if (
            frame["kind"] != "baseline"
            and scores[1]
            and scores[2]
            and (
                frame["kind"] != "confirmation"
                or frame["configs"]["candidate"] != frame["configs"]["root"]
            )
            and Fraction(scores[2]["error_m"]) + Fraction(1, 4000) > Fraction(scores[1]["error_m"])
        ):
            failures.append([v, "candidate", "insufficient_gain"])
    status = "supported"
    if failures:
        status = "rejected"
    if unavailable or (frame["kind"] != "baseline" and any(x[1] != "candidate" for x in failures)):
        status = "unresolved"
    return {"status": status, "failures": failures, "readings": results}


def fixed_configs(protocol, i):
    artifacts = [protocol["baseline"]] + [s["candidate"] for s in protocol["stages"]]
    if not i:
        parent = candidate = artifacts[0]
    elif i < len(artifacts):
        parent = artifacts[protocol["stages"][i - 1]["expected_fixed_parent"]]
        candidate = artifacts[i]
    else:
        candidate = artifacts[protocol["stages"][-1]["expected_fixed_parent"]]
        parent = artifacts[
            protocol["stages"][artifacts.index(candidate) - 1]["expected_fixed_parent"]
        ]
    return {"root": artifacts[0], "parent": parent, "candidate": candidate}


def verify_fixed(frames, spec):
    """A fixed artifact stream ceases to be matched at the first unintended parent."""
    check(len(frames) == len(spec["fixed"]), "missing stage")
    previous = current = spec["baseline"]
    decisions = []
    seen = set(spec["development_mm_s"])
    for i, (frame, velocities) in enumerate(zip(frames, spec["fixed"], strict=True)):
        configs = fixed_configs(spec, i)
        last = i == len(frames) - 1
        check(frame["protocol"] == sha(spec) and frame["index"] == i, "wrong study or order")
        check(
            frame["bindings"] == frames[0]["bindings"] and frame["rule"] == spec["rules"],
            "runtime or rules changed",
        )
        check(
            frame["velocities"] == [50, *velocities] and not seen.intersection(velocities), "panel"
        )
        seen.update(velocities)
        check(
            frame["kind"] == ("baseline" if not i else "confirmation" if last else "proposal"),
            "role",
        )
        check(frame["configs"] == configs and frame["prior"] == sha(decisions), "fixed stream")
        check(configs["parent"] == (previous if last else current), "diverged parent")
        decision = assess(frame)
        if decision["status"] == "supported" and not last:
            previous, current = current, configs["candidate"]
        if last:
            check(configs["candidate"] == current, "final artifact")
        decisions.append(decision)
    return decisions
