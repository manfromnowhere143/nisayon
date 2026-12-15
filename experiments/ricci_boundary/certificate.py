"""Check the information bound by enumerating starts against an absolute clock."""

from itertools import combinations, product

from nisayon.engine.contact_rules import require

from ..ricci_timing.contract import PERIOD
from .advice import PAIRS, solve


def clock(pair, queued, start, *, fast=15_000_000, slow=45_000_000):
    """Return the decisions a policy must make to realize one successful path.

    The callback sees past outcomes only. The clock runs through at least
    three ordinary opportunities to include any occupancy past the last hold.
    """
    log = {}
    history = ""
    ready = streak = 0
    for tick in range(225, 234):
        target = (tick - 225) * PERIOD
        deadline = target + PERIOD
        eligible = ready < deadline if queued else ready <= target
        if tick <= 230:
            run = start(history)
            log[history] = run
        else:
            run = eligible
        if run and not eligible:
            return None
        state = "."
        if run:
            begin = max(target, ready)
            ready = begin + fast if tick in pair or tick > 230 else max(begin + fast, target + slow)
            state = "+" if ready <= deadline else "-"
        history += state
        streak = 0 if state == "+" else streak + 1
        if streak == 3:
            return None
    return log


def paths(pair, queued):
    for actions in product((False, True), repeat=6):
        log = clock(pair, queued, lambda h, actions=actions: actions[len(h)])
        if log is not None:
            yield log


def compatible(left, right):
    # A pair of successful paths can share a policy exactly when their
    # choices agree for every common observation history.
    return all(left[h] == right[h] for h in left.keys() & right.keys())


def verify(certificate):
    queued = certificate["queued"]
    options = {p: list(paths(p, queued)) for p in PAIRS}
    viable = {p for p, traces in options.items() if traces}
    require(set(certificate["viable"]) == viable, "wrong feasible schedules")
    packing = certificate["packing"]
    require(set(packing) <= viable and len(set(packing)) == len(packing), "bad lower bound")
    for p, q in combinations(packing, 2):
        require(
            not any(compatible(a, b) for a in options[p] for b in options[q]),
            "indistinguishability claim refuted",
        )
    messages = certificate["messages"]
    covered = set()
    for message in messages:
        for pair in message["cases"]:
            keys = message["submit_after"]
            require(clock(pair, queued, keys.__contains__) is not None, "policy fails at endpoint")
            covered.add(pair)
    require(covered == viable and len(messages) == len(packing), "bounds do not match")
    require(certificate["bits"] == (len(messages) - 1).bit_length(), "wrong message width")
    return sum(len(v) for v in options.values())


if __name__ == "__main__":
    for queued in (False, True):
        solution = solve(queued)
        print(
            "pending" if queued else "immediate",
            verify(solution),
            "surviving start patterns",
            len(solution["messages"]),
            "messages",
        )
