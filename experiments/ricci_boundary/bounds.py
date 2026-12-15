"""Optimistic opportunity bound. No physics or cost estimate for an unmeasured call."""

from itertools import product

from nisayon.engine.contact_rules import require

from ..ricci_timing.contract import PERIOD, WINDOW


def possible(starts, fast, floor, queued):
    """Check an exact subset of jobs that run, allowing zero work on fast replies.

    Any real survivor has a subset of actual starts. Replaying that subset with
    earliest permissible service can only decrease each successive ready time.
    Inductively those starts remain possible, and accepting every timely reply can
    only shorten a refusal streak. A surviving subset is necessary, not sufficient.
    """
    ready = misses = 0
    for tick in WINDOW:
        release = (tick - WINDOW[0]) * PERIOD
        edge = release + PERIOD
        timely = False
        if tick in starts:
            if ready >= edge if queued else ready > release:
                return False
            ready = max(ready, release + (0 if tick in fast else floor))
            timely = ready <= edge
        misses = 0 if timely else misses + 1
        if misses == 3:
            return False
    return True


def screen():
    subsets = [
        frozenset(t for t, use in zip(WINDOW, bits, strict=True) if use)
        for bits in product((False, True), repeat=len(WINDOW))
    ]
    result = {}
    for queued in (False, True):
        for case, fast in (("A", {225, 228}), ("B", {226, 228})):
            feasible = [s for s in subsets if possible(s, fast, 41_000_000, queued)]
            counts = {
                action: sum((225 in s) == start for s in feasible)
                for action, start in (("start", True), ("omit", False))
            }
            require(counts["omit" if case == "A" else "start"] == 0, "bound refuted")
            require(fast in feasible, "informed calendar ruled out")
            result[case + ("_pending" if queued else "_immediate")] = counts
    return result


if __name__ == "__main__":
    import json

    print(json.dumps(screen(), indent=2))
