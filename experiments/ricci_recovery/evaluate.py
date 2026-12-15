"""The eight paired resets, rather than controller calls, determine advancement."""

from itertools import combinations

from nisayon.engine.contact_rules import same

from ..ricci_state.study import paired
from .panel import BLOCKS


def matched(candidate, baseline):
    # A comparison can be attributed to a selective rescue only at a shared
    # original solve with an actually applied alternative and a timely veto.
    old = {r["tick"]: r for r in baseline["opportunities"]}
    for job in candidate["opportunities"]:
        if not job["applied"]:
            continue
        before = old.get(job["tick"])
        return bool(
            before
            and before["prefix"] == job["prefix"]
            and before["qp"]["route"] == "fallback"
            and not before["late"]
        )
    return False


def decide(rows):
    same(
        [[r["block"], r["policy"]] for r in rows],
        [[i, p] for i, (_, _, _, order) in enumerate(BLOCKS) for p in order],
        "invalid panel order",
    )
    blocks = [{r["policy"]: r for r in rows[i : i + 4]} for i in range(0, len(rows), 4)]
    scores = [{arm: r["measured"] for arm, r in b.items()} for b in blocks]
    pairs = {a + b: paired(scores, a, b) for b, a in combinations("ABCD", 2)}
    qualified = {}
    for a in "BCD":
        pair = pairs[a + "A"]
        if a != "D":
            pair["matched"] = [i for i in pair["wins"] if matched(blocks[i][a], blocks[i]["A"])]
        qualified[a] = (
            len(pair["wins"]) >= 2
            and not pair["losses"]
            and (a == "D" or len(pair["matched"]) >= 2)
            and all(not b[a]["violations"] for b in scores)
            and all(scores[i][a]["outcome"] == "supported" for i in (0, 4))
        )
    # Prefer B, then D, then C on identical outcomes. A qualifying competitor
    # cannot be displaced by a rule that loses a paired task to it.
    candidates = [a for a in "BDC" if qualified[a]]
    survivors = [
        a for a in candidates if all(not paired(scores, a, b)["losses"] for b in candidates)
    ]
    return {
        "pairs": pairs,
        "qualified": qualified,
        "further_testing": survivors[0] if survivors else None,
    }
