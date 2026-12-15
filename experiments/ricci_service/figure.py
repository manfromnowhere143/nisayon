"""Render the four measured job 325 timelines in actual order, in milliseconds."""

import argparse
from pathlib import Path

from nisayon.engine.contact_rules import require, same

from .reader import differences, read


def timeline():
    runs = [read("N126", i, sensors="attested") for i in range(4)]
    for a, b in ((0, 1), (2, 3)):
        diff = differences(runs[a], runs[b])
        same([diff[k] for k in ("selected", "drive", "sensor")], [325, 326, 327], "different order")
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="465" viewBox="0 0 960 465" role="img" aria-labelledby="title desc">',
        '<title id="title">Which command was ready at 20 milliseconds?</title>',
        '<desc id="desc">Four runs on the same G1 reset. In both held runs the driver computed a fallback within half a millisecond, before the worker returned. All four finished inspection.</desc>',
        '<rect width="960" height="465" fill="#f5f8fa"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]
    navy, muted, green, rust = "#132f46", "#405e72", "#08766e", "#a53d24"

    def label(x, y, text, color=navy, size=18, bold=False, align="start"):
        out.append(
            f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{align}" font-size="{size}" font-weight="{700 if bold else 400}">{text}</text>'
        )

    def x(ms):
        return round(154 + 25 * ms, 2)

    label(27, 42, "Which command was ready at 20 ms?", size=30, bold=True)
    label(
        27,
        75,
        "Job 325 on the same simulated reset. All four services finished inspection.",
        muted,
        20,
    )
    label(27, 122, "Run", muted)
    label(x(20), 122, "Deadline", rust, bold=True, align="middle")
    label(920, 122, "Selected", muted, align="end")
    for t in (0, 5, 10, 15, 20, 25):
        color = rust if t == 20 else "#cad8df"
        out.append(f'<path d="M{x(t)} 133V330" stroke="{color}" stroke-width="2"/>')
        label(x(t), 354, f"{t} ms", muted, 17, align="middle")
    for i, run in enumerate(runs):
        r = run.rows[325]
        require(
            run.outcome == "supported" and r.job.accepted and r.backup.eligible, "different result"
        )
        held = 325 in run.identity.delayed_replies
        same(r.selection, "backup" if held else "proposal", "decision")
        backup = (r.backup_window.latest_ns - r.target_ns) * 1e-6
        validated = (r.job.validated_ns - r.target_ns) * 1e-6
        require(0 <= backup < 0.5 and 0 < validated < 25, "out of range")
        y = 157 + i * 49
        color = rust if held else navy
        label(27, y + 6, f"{i + 1}   " + ("Held" if held else "Sham"), color, 19, True)
        out.append(f'<path d="M{x(backup)} {y}H{x(validated)}" stroke="{color}" stroke-width="3"/>')
        out.append(f'<rect x="{x(backup) - 6}" y="{y - 6}" width="12" height="12" fill="{green}"/>')
        out.append(f'<circle cx="{x(validated)}" cy="{y}" r="6" fill="{color}"/>')
        label(x(validated) + 12, y + 6, f"{validated:.2f}", color, 17, True)
        label(
            920, y + 6, "Fallback" if held else "Worker", green if held else navy, 19, True, "end"
        )
    out.append('<rect x="28" y="383" width="13" height="13" fill="#08766e"/>')
    label(52, 396, "Fallback computed by 0.43 ms", green, 18, True)
    out.append('<circle cx="375" cy="389" r="6" fill="#132f46"/>')
    label(392, 396, "Worker reply validated", navy, 18, True)
    out.append('<rect x="0" y="417" width="960" height="48" fill="#132f46"/>')
    label(
        480,
        448,
        "First difference in each pair      325   selection      →      326   drive      →      327   sensor",
        "#ffffff",
        19,
        True,
        "middle",
    )
    return "\n".join([*out, "</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.parse_args().out.write_text(timeline())
