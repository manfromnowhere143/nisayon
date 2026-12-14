"""Frozen exposed G1 comparison. The assignment never enters the policy."""

from examples.qualification.g1_latch import plan as previous

SCHEMA = "nisayon.g1.drive_observation.v1"
MOTOR = 7
DOF = MOTOR + 6
INTERVAL = 333
STEP = previous.STEP
ORIGIN = STEP * 10 * INTERVAL
PPM = 1_000_000
LEVELS = (250000, 500000, 750000, 875000, PPM)
PATTERNS = {"A": (1, 2, 5, 6, 7), "B": (1, 3, 4, 5, 8)}


def manifest(bindings, run_id):
    base, frame = previous.manifest("retry", bindings, run_id)
    slot = base["assignments"][0]
    slots = [dict(slot, profile="intact", loss_ppm=0, affected=[])]
    for depth in LEVELS:
        for name, mask in PATTERNS.items():
            slots.append(
                dict(
                    slot,
                    profile=name + str(depth),
                    loss_ppm=depth,
                    affected=list(mask),
                    disabled=list(mask) if depth == PPM else [],
                )
            )
    return dict(base, case="drive_observation", motor=MOTOR, assignments=slots), frame


def profile(slot):
    return tuple(slot["loss_ppm"] if i in slot["affected"] else 0 for i in range(10))
