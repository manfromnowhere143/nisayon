"""Plot actual queue, seal and next backup times for both waits, without averaging."""

import argparse
from math import ceil
from pathlib import Path
from xml.sax.saxutils import escape

from nisayon.engine.contact_rules import require

from ..ricci_timing.review import checked
from .protocol import DATA

NAVY = "#132f46"
INK = "#425d71"
TEAL = "#00695c"
RUST = "#a23913"
CASES = (
    ("ordinary", 7, "No hold"),
    ("wait", 7, "At wait return"),
    ("before", 2, "Before capture"),
    ("after", 5, "After queueing"),
)


def render(result):
    found = {
        (r["challenge"], r["block"], r["mode"]): r for r in result["trials"] if r["phase"] == "wait"
    }
    items = [(title, found[k, b, mode]) for k, b, title in CASES for mode in ("trace", "short")]
    require(
        all(r["focus_window"] and "next_publication" in r["focus_window"] for _, r in items),
        "unreached example",
    )
    maximum = max(50, 10 * ceil(max(r["focus_window"]["next_publication"] for _, r in items) / 1e7))
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 626" width="1040" height="626" role="img" aria-labelledby="title desc">',
        '<title id="title">When could a fresh command reach the receiver?</title>',
        '<desc id="desc">Eight measured histories. Each pair uses the same reset and imposed hold. The next backup needs both a fresh sample and another turn of the control loop.</desc>',
        '<rect width="1040" height="626" rx="12" fill="#f6f9fb"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]
    add = out.append

    def text(x, y, s, size=14, color=INK, bold=False, anchor="start"):
        add(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{600 if bold else 400}" text-anchor="{anchor}">{escape(str(s))}</text>'
        )

    def x(ns):
        return round(254 + 535 * ns / (maximum * 1e6), 2)

    def mark(k, px, y, c):
        if k == "sample":
            add(f'<rect x="{px - 5}" y="{y - 5}" width="10" height="10" rx="1" fill="{TEAL}"/>')
        elif k == "seal":
            add(f'<path d="M {px} {y - 7} l 6 12 h -12 Z" fill="{NAVY}"/>')
        else:
            add(f'<circle cx="{px}" cy="{y}" r="5" fill="{c}"/>')

    text(30, 39, "When could the next command arrive?", 25, NAVY, True)
    text(
        30,
        66,
        "G1 simulation   /   Time from the assigned release   /   Absolute deadlines at 20 and 40 ms",
        16,
    )
    for px, label, kind in (
        (36, "Next sample queued", "sample"),
        (242, "Current port sealed", "seal"),
        (440, "Next backup published", "backup"),
    ):
        mark(kind, px, 98, INK)
        text(px + 14, 103, label)
    text(1010, 103, "One or two sleeps if time remains", 14, INK, False, "end")
    for i in range(4):
        add(f'<rect x="18" y="{156 + i * 99}" height="92" width="1004" rx="6" fill="white"/>')
    for tick in range(0, maximum + 1, 10):
        px = x(tick * 1e6)
        color = RUST if tick == 40 else NAVY if tick == 20 else "#c5d5df"
        add(f'<path d="M {px} 151 V 544" stroke="{color}" stroke-dasharray="4 4"/>')
        text(
            px,
            140,
            f"{tick} ms" if tick in (0, 20, 40) else tick,
            13,
            RUST if tick == 40 else INK,
            tick in (20, 40),
            "middle",
        )
    text(30, 140, "Hold position", 14, NAVY, True)
    text(163, 140, "Plan", 14, NAVY, True)
    text(897, 140, "Backup", 14, NAVY, True, "end")
    text(1008, 140, "Task", 14, NAVY, True, "end")
    for i, (title, r) in enumerate(items):
        w = r["focus_window"]
        y = 183 + (i // 2) * 99 + (i % 2) * 37
        if not i % 2:
            text(30, y + 3, title, 15, NAVY, True)
            text(30, y + 29, f"Block {r['block']} · job {r['focus_tick']}", 13)
        text(164, y + 5, "Two" if r["mode"] == "trace" else "One", 14)
        text(234, y + 5, f"#{r['trial']}", 12, INK, False, "end")
        color = TEAL if w["next_publication"] <= 40_000_000 else RUST
        add(
            f'<path d="M {x(0)} {y} H {x(w["next_publication"])}" stroke="#a4b8c7" stroke-width="2"/>'
        )
        if w["hold"]:
            a, b = w["hold"]
            add(f'<path d="M {x(a)} {y} H {x(b)}" stroke="#eed1b8" stroke-width="8"/>')
        for key, field, dy in (
            ("sample", "queued", -8),
            ("seal", "sealed", 0),
            ("backup", "next_publication", 8),
        ):
            mark(key, x(w[field]), y + dy, color)
        text(897, y + 5, f"{w['next_publication'] / 1e6:.2f} ms", 15, color, True, "end")
        text(1008, y + 5, "Finished" if r["task"] else "Stopped", 14, NAVY, False, "end")
    text(
        30,
        578,
        "Tan bars show the imposed holds. A red time places publication past the next deadline.",
        15,
        INK,
    )
    text(
        30,
        603,
        "The queue belongs to the simulator. The controller receives its sample on the next release.",
        15,
        NAVY,
        True,
    )
    return "\n".join(out + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    from .pins import ASSESSMENT

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    with args.out.open("x", encoding="utf-8") as f:
        f.write(render(checked(DATA / "assessment.json", ASSESSMENT)))
