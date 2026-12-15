"""Small, pinned views of exposed records. No owner code, network or simulator."""

from __future__ import annotations

import hashlib
from fractions import Fraction
from importlib.resources import files
from typing import NamedTuple, TypedDict

from nisayon import __version__
from nisayon.engine.io import decode_json


class StudyReport(TypedDict):
    schema: str
    version: str
    name: str
    study: str
    decision: str
    summary: str
    scope: str
    deployment: str
    guide: str
    input_sha256: str
    details: dict


class _Study(NamedTuple):
    study: str
    title: str
    guide: str
    scope: str
    file: str
    sha256: str


STUDIES = {
    "lift": _Study(
        "N115",
        "Lift a block before the deadline",
        "docs/reviews/verification-2026-12-15/README.md",
        "120 exposed pairs of simulated height traces. No new resets or population inference.",
        "lift.jsonl",
        "b468a88031bab0e8633c16c845448af1196056e56b8257ca548c6d10ec9de217",
    ),
    "hold": _Study(
        "N118",
        "Bound a continuous hold with a missing reading",
        "docs/reviews/hold-2026-12-15/README.md",
        "Constructed recorder example. The declared error and rate bounds are assumptions.",
        "hold.json",
        "d3d09a4a6c4110b22bda7323ea34a97a60b454cac2e16cc876e3ee477bac2f97",
    ),
    "ricci": _Study(
        "N122",
        "Compare Ricci controller memory after a missed deadline",
        "experiments/ricci_state/README.md",
        "50 reported G1 simulation trials. Recounts outcomes without rerunning physics or timing.",
        "ricci.json",
        "ebe3af0916bd6e55901dc1678c0aebba8cfab82321eed5fe9d0a45e94c81c425",
    ),
}


def _lift(raw: bytes) -> tuple[str, str, dict]:
    from nisayon.verification.frame import counts, score, verdict

    rows = [decode_json(line) for line in raw.splitlines()]
    pairs = list(zip(rows[::2], rows[1::2], strict=True))
    if len(pairs) != 120 or len({a["block"] for a, _ in pairs}) != 120:
        raise ValueError("Expected 120 distinct Lift pairs")
    for a, b in pairs:
        if (a["case"], b["case"]) != ("base", "normalization-1") or any(
            a[key] != b[key] for key in ("block", "seed", "initial")
        ):
            raise ValueError("Unmatched Lift pair")
    old = [score(a) for a, _ in pairs]
    new = [score(b) for _, b in pairs]
    reference, candidate = counts(old), counts(new)
    required = [108, *(x - 6 for x in reference[1:])]
    losses = [
        a["block"]
        for (a, _), before, after in zip(pairs, old, new, strict=True)
        if before[1] and not after[1]
    ]
    return (
        verdict(candidate, candidate, required),
        f"Final height passed on {candidate[0]}/120 resets (minimum {required[0]}). "
        f"Early lifts fell from {reference[1]} to {candidate[1]} (minimum {required[1]}).",
        dict(
            endpoints=["final", "early", "peak", "sustained"],
            reference=reference,
            candidate=candidate,
            required=required,
            early_loss_blocks=losses,
        ),
    )


def _hold(raw: bytes) -> tuple[str, str, dict]:
    from nisayon.instrumentation.hold import audit_hold

    result = audit_hold(
        raw,
        contract_sha256="3ca55f39b0939dae72e3060bb5632254a03690a4a701bbcf30efa25c72421b60",
        capture_sha256=STUDIES["hold"].sha256,
    )
    peak = result["peak"]
    low, high = (
        Fraction(peak[key]["numerator"], peak[key]["denominator"]) for key in ("minimum", "maximum")
    )
    return (
        result["status"],
        f"The same four readings permit peaks of {low} and "
        f"{high}. The limit is {result['tolerance']}.",
        result,
    )


def _ricci(raw: bytes) -> tuple[str, str, dict]:
    report = decode_json(raw)
    trials = report["trials"]
    arms = "ABCDE"
    if len(trials) != 50 or len({r["seed"] for r in trials}) != 10:
        raise ValueError("Expected ten matched Ricci blocks")
    for seed in {r["seed"] for r in trials}:
        if sorted(r["arm"] for r in trials if r["seed"] == seed) != list(arms):
            raise ValueError("Incomplete Ricci block")
    counts = {}
    for mode in ("measured", "controlled"):
        totals = {
            arm: sum(r["arm"] == arm and r[mode]["task"] is True for r in trials) for arm in arms
        }
        if totals != report["decision"][mode]["completions"]:
            raise ValueError("Ricci totals differ from the recorded decision")
        counts[mode] = totals
    stops = [
        {"arm": r["arm"], "seed": r["seed"], "ticks": r["ticks"]}
        for r in trials
        if r["measured"]["outcome"] == "unresolved"
    ]
    policies = {"A": "original", "B": "feedback", "C": "restore", "D": "clear", "E": "cold start"}
    completed = ", ".join(f"{policies[arm]} {n}/10" for arm, n in counts["measured"].items())
    assigned = sum(counts["controlled"].values())
    return (
        "keep_default" if report["decision"]["further_testing"] is None else "review",
        f"With measured timing, completed services were {completed}. "
        f"{len(stops)} stops remained unresolved. With only the assigned timing losses, "
        f"{assigned}/{len(trials)} services completed.",
        dict(
            policies=policies,
            completions=counts,
            unresolved=stops,
            recorded_further_testing=report["decision"]["further_testing"],
        ),
    )


def study(name: str) -> StudyReport:
    """Recompute a named, bundled example. The bundled pins check consistency only."""
    from . import ReviewError

    if not isinstance(name, str) or name not in STUDIES:
        raise ReviewError("invalid_input", "Choose a study from " + ", ".join(STUDIES))
    spec = STUDIES[name]
    try:
        raw = files(__package__).joinpath("studies", spec.file).read_bytes()
        if hashlib.sha256(raw).hexdigest() != spec.sha256:
            raise ValueError("Bundled study digest mismatch")
        decision, summary, details = {"lift": _lift, "hold": _hold, "ricci": _ricci}[name](raw)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ReviewError("invalid_evidence", str(exc)) from exc
    return StudyReport(
        schema="nisayon.study.v1",
        version=__version__,
        name=name,
        study=spec.study,
        decision=decision,
        summary=summary,
        scope=spec.scope,
        deployment="unresolved",
        guide=spec.guide,
        input_sha256=spec.sha256,
        details=details,
    )
