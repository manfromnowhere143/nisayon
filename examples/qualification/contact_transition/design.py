"""Exposed proposal grid. Keep all designs in force if their measurements disappoint."""

from nisayon.engine.contact_rules import ROOT

DEVELOPMENT = [{"seed": 11, "mass_g": 150}, {"seed": 23, "mass_g": 250}]
TERMINAL = [{"seed": 51071, "mass_g": 180}, {"seed": 51083, "mass_g": 220}]


def grid():
    joint = [
        {**ROOT, "mu_milli": mu, "cone_milli": 7 * mu // 10, "lift_mm": 70}
        for mu in (200, 350, 500, 600, 800)
    ]
    control = joint[3]
    return [
        ("root", ROOT, "ready"),
        *(("screen", candidate, "ready") for candidate in joint),
        ("screen", {**control, "park_mm": 20}, "ready"),
        ("screen", control, "slow"),
        ("screen", control, "interrupted"),
        ("screen", control, "missing_datum"),
        ("screen", control, "changed_mapping"),
        ("screen", control, "lost_carrier"),
    ]
