"""Compare actual treatments, retaining the frozen chronological calculation for audit."""

from collections import Counter
from statistics import median

from nisayon.engine.contact_rules import same

from .protocol import PHASES
from .rules import decide

ARMS = {name: arms for name, _, arms in PHASES}
COSTS = ("cpu_ns", "elapsed_ns", "peak_rss")


def contrast(trials, pair):
    """Execution order alternates. Always subtract the reference, never the first to run."""
    a, b = (trials[i] for i in pair["trials"])
    left, right = ARMS[pair["phase"]]
    if a["mode"] == right:
        a, b = b, a
    same((a["mode"], b["mode"]), (left, right), "missing comparator")

    def per_trial(r, k):
        return r[k] if k == "peak_rss" else r[k] / r["intervals"]

    clean = all(pair[k] for k in ("valid", "matched", "both_reached"))
    return dict(
        phase=pair["phase"],
        challenge=pair["challenge"],
        block=pair["block"],
        reference=a["trial"],
        candidate=b["trial"],
        eligible=clean,
        joint=int(b["joint"]) - int(a["joint"]),
        task=int(b["task"]) - int(a["task"]),
        ratios={k: per_trial(b, k) / per_trial(a, k) for k in COSTS},
    )


def balance(items):
    def axis(k):
        values = Counter(p[k] for p in items)
        return dict(wins=values[1], losses=values[-1], ties=values[0])

    return dict(
        pairs=len(items),
        eligible=sum(p["eligible"] for p in items),
        joint=axis("joint"),
        task=axis("task"),
        ratios={k: median(p["ratios"][k] for p in items) for k in COSTS},
    )


def decisions(trials, pairs, interference):
    raw = decide(trials, pairs)
    actual = [contrast(trials, p) for p in pairs]
    phases = {name: balance([p for p in actual if p["phase"] == name]) for name in ARMS}

    def gained(phase):
        return {
            (p["block"], p["challenge"])
            for p in actual
            if p["phase"] == phase
            and p["eligible"]
            and p["joint"] == 1
            and p["challenge"] in ("ordinary", "worker")
        }

    roles = raw["guards"] | dict(
        retained=all(
            min(p["task"], p["joint"]) >= 0 for p in actual if p["phase"] in ("wait", "light")
        ),
        repeated_gain=bool(gained("wait") & gained("light")),
        cost=all(
            value <= 1.10 for name in ("wait", "light") for value in phases[name]["ratios"].values()
        ),
        power_clear=not interference,
    )
    return dict(
        frozen_chronology=raw,
        by_treatment=actual,
        phases=phases,
        guards_by_treatment=roles,
        interference=interference,
        requires_resolution_test=all(roles.values()) and raw["requires_resolution_test"],
        separate_receiver_pairs=raw["separate_receiver_pairs"],
        promote=False,
    )
