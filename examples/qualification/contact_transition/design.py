"""Exposed proposal grid. Keep all designs in force if their measurements disappoint."""

from nisayon.engine.contact_rules import ROOT, same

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


TRANSFER = [{"seed": 61103, "mass_g": 170}, {"seed": 61117, "mass_g": 230}]


CHALLENGE = [{"seed": 62113, "mass_g": 195}, {"seed": 62137, "mass_g": 205}]


def service_grid(transfer=False):
    panel = CHALLENGE if transfer == "challenge" else TRANSFER if transfer else DEVELOPMENT
    return [
        {
            "recipe": {**ROOT, "mu_milli": mu, "cone_milli": slope, "lift_mm": lift},
            "condition": condition,
            "command_mm": command,
            "study": study,
        }
        for mu, slope, lift, study in (
            (500, 350, 70, "joint"),
            (600, 420, 70, "software"),
            (350, 420, 70, "lift_only"),
            (350, 245, 60, "cone_only"),
        )
        if not transfer or mu != 350
        for condition in panel
        for command in ((18, 24, 30, 36, 42) if mu != 350 else (30,))
    ]


def diagnostic_grid():
    return [
        {
            "name": name,
            "condition": condition,
            "recipe": dict(ROOT, mu_milli=mu, cone_milli=slope, lift_mm=lift),
        }
        for condition in TERMINAL
        for name, mu, slope, lift in (
            ("parent", 600, 420, 60),
            ("material_only", 500, 420, 60),
            ("controller_only", 600, 350, 70),
            ("joint", 500, 350, 70),
            ("software", 600, 420, 70),
        )
    ]


def refinement_grid():
    return [
        {**slot, "condition": condition}
        for condition in TERMINAL + CHALLENGE
        for slot in diagnostic_grid()[:5]
        if slot["name"] in ("joint", "software")
    ]


def schedule():
    for stage, (role, config, inspection) in enumerate(grid()):
        if inspection not in ("ready", "slow"):
            continue
        cells = (
            {"parent": ROOT}
            if role == "root"
            else {
                "parent": ROOT,
                "material_only": dict(ROOT, mu_milli=config["mu_milli"]),
                "controller_only": dict(config, mu_milli=ROOT["mu_milli"]),
                "joint": config,
            }
        )
        for condition in DEVELOPMENT:
            for name, artifact in cells.items():
                yield dict(stage=stage, cell=name, recipe=artifact, condition=condition)


def winner(report):
    """Development selection never reads a confirmation sample."""
    stages = report["stages"]
    same([(s["role"], s["candidate"], s["mode"]) for s in stages], grid(), "different screen")
    options = [
        (min(s["gain_m"]), -s["candidate"]["mu_milli"], s["candidate"])
        for s in stages[1:6]
        if s["outcome"] == "supported" and s["candidate"]["mu_milli"] != 600
    ]
    return max(options)[2] if options else None
