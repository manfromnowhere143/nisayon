"""Render all 45 trials with separate symbols for readiness and task outcome."""

import argparse
from pathlib import Path
from xml.sax.saxutils import escape

from nisayon.engine.contact_rules import same

from ..ricci_timing.review import checked
from .protocol import BLOCKS, CONDITIONS, COUNT, DATA, ROUTES
from .review import totals

TITLES = (
    "No imposed delay",
    "Worker ≥ 22 ms",
    "Driver ≥ 19 ms",
    "Driver ≥ 22 ms",
    "Source ≥ 22 ms",
)
NAVY = "#132f46"
INK = "#425d71"
TEAL = "#05665e"
RUST = "#943715"


def outcome(r):
    if r["joint"]:
        return "Pass", TEAL, "#d7eee8"
    if r["task"]:
        return "Wait", "#87520e", "#fff0d4"
    if r["measured"]["outcome"] == "unresolved":
        return "Stop", RUST, "#fae5df"
    return "Fail", RUST, "#fae5df"


def render(result):
    trials = result["trials"]
    same(len(trials), COUNT, "trial count")
    same(totals(trials), result["grid"], "different assignments")
    grid = {(r["block"], r["route"], r["challenge"]): r for r in trials}
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 534" width="1000" height="534" role="img" aria-labelledby="title desc">',
        '<title id="title">A command at the deadline and a complete tray task</title>',
        '<desc id="desc">Five conditions, three routes and three exposed reset blocks. Each cell describes one measured attempt.</desc>',
        '<rect width="1000" height="534" fill="#f6f9fb" rx="12"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def text(x, y, words, fill=NAVY, size=17, bold=False, anchor="start"):
        weight = 700 if bold else 400
        out.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{fill}" font-size="{size}" font-weight="{weight}">{escape(str(words))}</text>'
        )

    def marker(x, y, ready):
        if ready is None:
            out.append(f'<path d="M{x - 6} {y}h12" stroke="{INK}" stroke-width="2.5"/>')
        else:
            fill = NAVY if ready else "white"
            out.append(
                f'<circle cx="{x}" cy="{y}" r="5.8" stroke="{NAVY}" stroke-width="2.3" fill="{fill}"/>'
            )

    text(26, 39, "A command at the deadline and a complete tray task", size=27, bold=True)
    text(
        26,
        71,
        "G1 simulation    /    45 attempts    /    Each route was tested on the same three exposed resets.",
        INK,
    )
    text(26, 146, "Reset number", INK, 16)
    for k, route in enumerate(ROUTES):
        x = 212 + 256 * k
        text(x + 123, 112, route.title(), size=21, bold=True, anchor="middle")
        for n, b in enumerate(BLOCKS):
            text(x + 40 + n * 83, 146, b, INK, 17, True, "middle")
    for m, (case, title) in enumerate(zip(CONDITIONS, TITLES, strict=True)):
        y = 160 + 49 * m
        text(26, y + 27, title, size=18, bold=True)
        for k, route in enumerate(ROUTES):
            for n, b in enumerate(BLOCKS):
                x = 212 + 256 * k + 83 * n
                r = grid[b, route, case]
                label, color, bg = outcome(r)
                ready = None if r["focus"] is None else r["focus"]["choice"] != "none"
                status = "unreached" if ready is None else "ready" if ready else "empty"
                out.append(
                    f"<g><title>Trial {r['trial']}, reset {b}, {route}, {title}, {status}, {label}</title>"
                )
                out.append(f'<rect x="{x}" y="{y}" width="79" height="41" fill="{bg}" rx="5"/>')
                marker(x + 14, y + 21, ready)
                text(x + 27, y + 27, label, color, 17, True)
                out.append("</g>")
    out.append('<path d="M26 418H974" stroke="#ccd8df"/>')
    text(26, 450, "At the chosen release", size=17, bold=True)
    for x, label, ready in (
        (243, "Ready by 20 ms", True),
        (428, "Empty at 20 ms", False),
        (619, "Stopped earlier", None),
    ):
        marker(x, 444, ready)
        text(x + 16, 450, label)
    text(26, 485, "Across the task", size=17, bold=True)
    text(230, 485, "Pass", TEAL, 17, True)
    text(283, 485, "Finished with a command at every deadline")
    text(650, 485, "Wait", "#87520e", 17, True)
    text(700, 485, "Finished after a late backup")
    text(230, 515, "Stop", RUST, 17, True)
    text(283, 515, "Unresolved after three consecutive refusals")
    if any(outcome(r)[0] == "Fail" for r in trials):
        text(650, 515, "Fail", RUST, 17, True)
        text(700, 515, "Task violation")
    return "\n".join(out + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    from .pins import ASSESSMENT

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    with cli.parse_args().out.open("x") as f:
        f.write(render(checked(DATA / "assessment.json", ASSESSMENT)))
