"""Separate exact comparison using centers and boundary intersections.

No engine code or floating square roots. If an intersection of closed
disks exists, it contains a center or a point where two circles meet:
otherwise its whole boundary belongs to one disk, which it contains.
A zero-radius disk is covered by the center check.
"""

from itertools import combinations


def _apart(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 > (a[2] + b[2]) ** 2


def _nonpositive(a, b, h):
    """Sign test for a + b sqrt(h) <= 0, h >= 0. Square only like signs."""
    if not h or not b:
        return a <= 0
    if b > 0:
        return a <= 0 and b * b * h <= a * a
    return a <= 0 or a * a <= b * b * h


def _vertex_inside(first, second, disks):
    x, y, r = first
    dx, dy, s = second[0] - x, second[1] - y, second[2]
    d = dx * dx + dy * dy
    a = d + r * r - s * s
    h = 4 * d * r * r - a * a
    if d == 0 or h < 0:
        return False
    # The two points are (x,y) + (a*(dx,dy) ± sqrt(h)*(-dy,dx))/(2d).
    plus = minus = True
    for cx, cy, radius in disks:
        u = 2 * d * (x - cx) + a * dx
        v = 2 * d * (y - cy) + a * dy
        constant = u * u + v * v + h * d - (2 * d * radius) ** 2
        coefficient = 2 * (v * dx - u * dy)
        plus = plus and _nonpositive(constant, coefficient, h)
        minus = minus and _nonpositive(constant, -coefficient, h)
        if not (plus or minus):
            return False
    return True


def intersection(disks):
    """Return (all pairs overlap, whole family intersects)."""
    if not disks:
        return True, True
    disks = sorted(set(disks), key=lambda row: row[2] ** 2 - row[0] ** 2 - row[1] ** 2)
    if any(_apart(a, b) for a, b in combinations(disks, 2)):
        return False, False
    for x, y, _ in disks:
        if all(not _apart((x, y, 0), other) for other in disks):
            return True, True
    return True, any(_vertex_inside(a, b, disks) for a, b in combinations(disks, 2))


def compare(packet):
    plan = packet["contract"]
    bound, limit = plan["shared_radius"], plan["tolerance"]
    local = {r["trial_id"]: r["local_radius"] for r in plan["planned_trials"]}
    observed = [r for r in packet["capture"]["attempts"] if r["status"] == "observed"]
    free = [(*r["xy"], limit + local[r["trial_id"]]) for r in observed]
    reference = (0, 0, bound)
    possible = all(not _apart(d, reference) for d in free)
    pairs, joint = intersection([*free, reference])
    guaranteed = len(observed) == len(local)
    for x, y, r in free:
        allowed = 2 * limit - r - bound
        guaranteed &= allowed >= 0 and x * x + y * y <= allowed**2

    def status(fits):
        if not fits:
            return "violated"
        return "within_declared_bounds" if guaranteed else "unresolved"

    return {
        "individual": status(possible),
        "pairs": status(pairs),
        "ordinary": status(joint),
        "unrestricted": intersection(free)[1] if free else None,
    }
