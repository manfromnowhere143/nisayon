"""Review finite piecewise-constant drive hypotheses against one uncertain clock."""

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations

from nisayon.engine.actuation import loss_moments, review_actuation
from nisayon.instrumentation.clocks import MAX_NS, ClockFit, _clip, integer

MAX_SLOTS = 10


@dataclass(frozen=True, slots=True)
class Alignment:
    """A feasible assignment and one witnessing affine clock in ClockFit coordinates."""

    indices: tuple[int, ...]
    slope: Fraction
    offset: Fraction


def alignments(
    clock: ClockFit,
    sample_ns: tuple[int, ...],
    *,
    start_ns: int,
    step_ns: int,
    slots: int,
    jitter_ns: int = 0,
) -> tuple[Alignment, ...]:
    """Enumerate exactly the slot sequences feasible for one shared affine clock.

    Use a calibration returned by fit_clock. Samples are point observations.
    Slots include their left endpoint and exclude their right. Reject a window
    extending beyond the model instead of conditioning on a convenient clock.
    """
    integer(slots, "slots", 1, MAX_SLOTS)
    integer(step_ns, "step_ns", 1)
    integer(start_ns, "start_ns", 0, MAX_NS - step_ns * slots)
    if not isinstance(clock, ClockFit) or not clock.vertices:
        raise ValueError("a fitted clock is required")
    if not isinstance(sample_ns, tuple) or not 1 <= len(sample_ns) <= MAX_SLOTS:
        raise ValueError("expected one to ten ordered timestamps")
    integer(jitter_ns, "jitter_ns")
    for t in sample_ns:
        integer(t, "sample_ns", clock.valid_from_ns + jitter_ns, clock.valid_until_ns - jitter_ns)
    if any(a + 2 * jitter_ns >= b for a, b in zip(sample_ns, sample_ns[1:], strict=False)):
        raise ValueError("source jitter intervals must be strictly ordered")
    origin = start_ns - clock.target_origin_ns
    deltas = tuple(t - clock.source_origin_ns for t in sample_ns)
    regions = [((), clock.vertices)]
    for dx in deltas:
        # A slot is possible iff the mapped latest capture reaches its start
        # and the mapped earliest capture strictly precedes its end.
        times = [
            rate * (dx + j) + offset - origin
            for rate, offset in clock.vertices
            for j in (-jitter_ns, jitter_ns)
        ]
        if min(times) < 0 or max(times) >= slots * step_ns:
            raise ValueError("clock may put an observation outside the modeled interval")
        updated = []
        for prefix, polygon in regions:
            for index in range(min(times) // step_ns, max(times) // step_ns + 1):
                lo = origin + index * step_ns
                cell = _clip(polygon, -dx - jitter_ns, -1, -lo)
                if cell:
                    cell = _clip(cell, dx - jitter_ns, 1, lo + step_ns)
                if cell and any(r * (dx - jitter_ns) + b < lo + step_ns for r, b in cell):
                    updated.append(((*prefix, index), cell))
        regions = updated
    result = []
    for indices, vertices in regions:
        # Intersections above are closed. The mean is strictly inside every
        # open upper constraint unless the entire cell lies on that face.
        rate = sum(x for x, _ in vertices) / len(vertices)
        offset = sum(y for _, y in vertices) / len(vertices)
        if all(
            rate * (dx - jitter_ns) + offset - origin < (k + 1) * step_ns
            for dx, k in zip(deltas, indices, strict=True)
        ):
            result.append(Alignment(indices, rate, offset))
    if not result:
        raise ValueError("empty calibration")
    return tuple(result)


def _additional(positive, negative, positions=range(MAX_SLOTS)):
    # Projecting onto a proposed set of trusted, slot-resolved measurements
    # is sufficient exactly when the two decision images are disjoint.
    for count in range(1, len(positions) + 1):
        for option in combinations(positions, count):
            mask = sum(1 << k for k in option)
            if {x & mask for x in positive}.isdisjoint(y & mask for y in negative):
                return list(option)
    raise ValueError("one history has opposed outcomes")


def _same_clock(samples, sample_ns, clocks, positive, max_inversions):
    """Minimum fixed subset of the existing gaps, with the original error budget.

    Build complete received words for both labels. Keep the same alignment
    for the known bits and every completion. Two different explanations may
    use different clocks. Overlap gives a record no subset can distinguish.
    """
    gaps = tuple(i for i, v in enumerate(samples) if v is None)
    known = sum(1 << i for i, v in enumerate(samples) if v is not None)
    observed = sum(1 << i for i, v in enumerate(samples) if v)
    words = {True: set(), False: set()}
    for cell in clocks:
        for mask in cell["masks"]:
            predicted = sum(((mask >> k) & 1) << i for i, k in enumerate(cell["slots"]))
            words[mask in positive].add(predicted)

    def received(predictions):
        # At most 1024 possible received words, even with unrestricted endpoints.
        return {
            word
            for word in range(1 << len(samples))
            if word & known == observed
            and any((word ^ truth).bit_count() <= max_inversions for truth in predictions)
        }

    a, b = received(words[True]), received(words[False])
    if overlap := a & b:
        example = min(overlap)
        return {
            "status": "indistinguishable",
            "additional_sample_ns": None,
            "common_loss_readings": [bool(example >> i & 1) for i in range(len(samples))],
        }
    choice = _additional(a, b, gaps)
    return {
        "status": "separable",
        "additional_sample_ns": [sample_ns[i] for i in choice],
        "common_loss_readings": None,
    }


def review_drive(
    samples: tuple[bool | None, ...],
    *,
    sample_ns: tuple[int, ...],
    clock: ClockFit,
    start_ns: int,
    step_ns: int,
    outcomes: Mapping[tuple[int, ...], str],
    powered_ends: bool,
    moments: tuple[int | None, int | None, int | None] = (None, None, None),
    max_inversions: int = 0,
    jitter_ns: int = 0,
) -> dict:
    """All explanations of a constant-per-slot, common binary interruption.

    True means observed loss. None is an explicit gap. Use a single clock
    calibration per session. Each point may move within a disjoint source
    jitter interval. The bound counts wrong readings, not wrong clock markers,
    missing channels or common cause failures. Only already applicable labels
    belong here. Inconsistent data are invalid. An unsupported measurement
    premise must be handled before this numerical operation.
    """
    if type(powered_ends) is not bool or not isinstance(outcomes, Mapping):
        raise ValueError("invalid domain or outcome table")
    if (
        not isinstance(samples, tuple)
        or not isinstance(sample_ns, tuple)
        or len(samples) != len(sample_ns)
        or any(v is not None and type(v) is not bool for v in samples)
    ):
        raise ValueError("expected one binary sample or null per timestamp")
    integer(max_inversions, "max_inversions", 0, len(samples))
    grid = alignments(
        clock, sample_ns, start_ns=start_ns, step_ns=step_ns, slots=MAX_SLOTS, jitter_ns=jitter_ns
    )
    domain = [None] * MAX_SLOTS
    if powered_ends:
        domain[0] = domain[-1] = False
    if (
        not isinstance(moments, tuple)
        or len(moments) != 3
        or any(v is not None and (type(v) is not int or v < 0) for v in moments)
    ):
        raise ValueError("expected three nonnegative loss moments or gaps")
    universe = review_actuation(domain, outcomes=outcomes).possible
    # Empty intersections are valid computations with an invalid input record.
    all_masks = (
        universe
        if moments == (None, None, None)
        else tuple(
            h
            for h in universe
            if all(a is None or a == b for a, b in zip(moments, loss_moments(h), strict=True))
        )
    )
    if powered_ends and any(0 in h or 9 in h for h in outcomes):
        raise ValueError("label outside powered endpoint contract")
    candidates = {}
    clocks = []
    for fit in grid:
        members = []
        for h in all_masks:
            errors = sum(
                v is not None and (k in h) != v for v, k in zip(samples, fit.indices, strict=True)
            )
            if errors <= max_inversions:
                candidates[h] = outcomes.get(h)
                members.append(sum(1 << k for k in h))
        if members:
            clocks.append(
                {
                    "slots": list(fit.indices),
                    "rate": str(fit.slope),
                    "offset_ns": str(fit.offset),
                    "masks": sorted(members),
                }
            )
    if not candidates:
        return {
            "outcome": "invalid",
            "reasons": ["no_compatible_history"],
            "alignments": [],
            "witness": None,
            "additional_exact_slots": None,
            "same_clock": None,
            "compatible": [],
        }
    positive = [h for h, label in candidates.items() if label == "supported"]
    negative = [h for h, label in candidates.items() if label == "rejected"]
    reasons = []
    if None in candidates.values():
        reasons.append("missing_labels")
    if "unresolved" in candidates.values():
        reasons.append("unresolved_labels")
    witness = None
    extra = None
    same_clock = None
    if positive and negative:
        reasons.append("opposed_outcomes")
        witness = {"supported": list(positive[0]), "rejected": list(negative[0])}
        if len(reasons) == 1:
            good = {sum(1 << k for k in h) for h in positive}
            same_clock = _same_clock(samples, sample_ns, clocks, good, max_inversions)
            extra = _additional(
                good,
                [sum(1 << k for k in h) for h in negative],
            )
    return {
        "outcome": "unresolved" if reasons else ("supported" if positive else "rejected"),
        "reasons": reasons,
        "witness": witness,
        "additional_exact_slots": extra,
        "same_clock": same_clock,
        "compatible": [
            {"lost": list(h), "outcome": label} for h, label in sorted(candidates.items())
        ],
        "alignments": clocks,
        "clock_origins_ns": [clock.source_origin_ns, clock.target_origin_ns],
    }
