"""Free, unsaturated axis, exact hold, one sample of computational delay."""

import numpy as np
from scipy.linalg import expm

GAINS = {"original": (3000, 14, 0), "soft": (1500, 7, 0), "split": (1500, 7, 1500)}
ALPHA = 0.05


def transition(controller, mass=0.03):
    kp, kd, slow = GAINS[controller]
    # State = position, velocity, held force, filtered error.
    a = np.zeros((4, 4))
    a[0, 1] = 1
    a[1, 1:3] = [-2 / mass, 1 / mass]
    step = expm(0.002 * a)
    step[2] = [-kp, -kd, 0, slow]
    step[3] = [-ALPHA, 0, 0, 1 - ALPHA] if slow else 0
    return step


def radius(controller, mass=0.03):
    return float(max(abs(np.linalg.eigvals(transition(controller, mass)))))
