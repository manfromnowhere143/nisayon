"""Draw the N122 comparison and two recorded misses from the pinned evidence."""

import argparse
from html import escape

from ..ricci_timing.contract import HORIZON, PERIOD
from ..ricci_timing.review import checked
from .pins import PANEL, REPORT
from .protocol import ARMS
from .study import HERE

DATA = HERE / "evidence"
INK, MUTED, TEAL, RUST = "#132f46", "#405e72", "#08766e", "#a44223"


def label(x, y, text, size=18, color=INK, *, bold=False, center=False):
    anchor = "middle" if center else "start"
    return (
        f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" '
        f'font-size="{size}" font-weight="{700 if bold else 400}">{escape(text)}</text>'
    )


def drawing(title, description, height, marks):
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
            f'viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title>',
            f'<desc id="desc">{escape(description)}</desc>',
            '<rect width="100%" height="100%" fill="#f5f8fa"/>',
            '<g font-family="Arial, Helvetica, sans-serif">',
            label(30, 46, title, 30, bold=True),
            *marks,
            "</g></svg>\n",
        ]
    ).encode()


def services():
    trials = checked(DATA / "report.json", REPORT)["trials"]
    names = ("Original", "Feedback only", "Restore if late", "Clear if late", "Always cold")
    schedules = [(), (226, 229), (299,), (298, 301), (680,)]
    marks = [
        label(
            30,
            78,
            "Each column follows one reset across all five policies in the G1 simulation.",
            19,
            MUTED,
        ),
        label(30, 123, "Planned delays", 17, MUTED),
        label(30, 152, "Sole friction", 17, MUTED),
        label(889, 152, "Finished", 17, MUTED, center=True),
    ]
    totals = dict.fromkeys(ARMS, 0)
    for group, holds in enumerate(schedules):
        x = 287 + 120 * group
        heading = " + ".join(map(str, holds)) or "None"
        marks.append(label(x, 123, heading, bold=True, center=True))
        for mu, col in [(600, x - 27), (650, x + 27)]:
            marks.append(label(col, 152, f"{mu / 1000:.2f}", 17, MUTED, center=True))
            block = [t for t in trials if tuple(t["holds"]) == holds and t["mu_milli"] == mu]
            if len({t["seed"] for t in block}) != 1 or sorted(t["arm"] for t in block) != list(
                ARMS
            ):
                raise ValueError("expected five policies on one reset")
            for t in block:
                arm = t["arm"]
                y = 188 + 46 * ARMS.index(arm)
                finished = t["measured"]["outcome"] == "supported"
                totals[arm] += finished
                fill = "#daeeeb" if finished else "#fce3d5"
                marks.append(
                    f'<rect x="{col - 25}" y="{y - 20}" width="50" height="40" rx="3" fill="{fill}"/>'
                )
                if finished:
                    marks.append(
                        f'<path d="M{col - 9} {y}l6 6 12 -13" fill="none" stroke="{TEAL}" stroke-width="3.5"/>'
                    )
                else:
                    marks.append(
                        label(col, y + 7, str(t["ticks"]), 20, RUST, bold=True, center=True)
                    )
    for i, (arm, name) in enumerate(zip(ARMS, names, strict=True)):
        y = 195 + i * 46
        marks.extend(
            [
                label(30, y, arm, 18, MUTED),
                label(59, y, name, 19, bold=True),
                label(889, y, f"{totals[arm]} / 10", 21, bold=True, center=True),
            ]
        )
    marks.extend(
        [
            f'<path d="M31 428l6 6 12 -13" fill="none" stroke="{TEAL}" stroke-width="3.5"/>',
            label(60, 435, f"Finished all {HORIZON} intervals", 18, TEAL, bold=True),
            label(
                337, 435, "Numbers show intervals completed before an unresolved stop.", 18, RUST
            ),
        ]
    )
    return drawing(
        "Which tray runs reached inspection?",
        "Completed services out of ten with measured timing. "
        + ", ".join(f"{name} {n}" for name, n in zip(names, totals.values(), strict=True)),
        462,
        marks,
    )


def deadlines():
    panel = DATA / "panel"
    index = checked(panel / "index.json", PANEL)
    marks = [
        label(
            30,
            79,
            "Elapsed time from release to receiver validation in two interrupted simulations.",
            19,
            MUTED,
        ),
        label(30, 121, "Trial / tick", 17, MUTED),
    ]
    for ms in range(0, 51, 10):
        x = 160 + 15 * ms
        edge = ms * 1_000_000 == PERIOD
        color = RUST if edge else MUTED
        text = f"{ms} ms" + (" deadline" if edge else "")
        marks.append(label(x, 121, text, 17, color, bold=edge, center=True))
        marks.append(f'<path d="M{x} 134v147" stroke="#d6e0e6"/>')
    for i, (trial, tick) in enumerate([(5, 67), (14, 618)]):
        packet = checked(panel / f"{trial:02}.json.gz", index["trials"][trial])
        record = packet["record"]
        job = record["events"][tick]["job"]
        reply = job["reply"]
        release = record["origin"] + tick * PERIOD
        start, end, valid = [
            (t - release) / 1e6 for t in (reply["entry"], reply["returned"], job["validated"])
        ]
        y = 157 + 95 * i
        marks.extend(
            [
                label(30, y + 6, f"{trial:02}  /  {tick}", 19, bold=True),
                f'<path d="M160 {y}h{15 * valid:.2f}" stroke="#b6cad6" stroke-width="18"/>',
                f'<path d="M{160 + 15 * start:.2f} {y}h{15 * (end - start):.2f}" stroke="{TEAL}" stroke-width="18"/>',
                f'<circle cx="{160 + 15 * valid:.2f}" cy="{y}" r="6" fill="{RUST}"/>',
                label(160, y + 40, f"Call from {start:.2f} to {end:.2f} ms", 17, TEAL, bold=True),
                label(488, y + 40, f"Validated at {valid:.2f} ms", 17, RUST, bold=True),
                label(731, y + 40, f"Thread CPU  {reply['cpu'] / 1e6:.2f} ms", 17, MUTED),
            ]
        )
    x = 160 + 15 * PERIOD / 1e6
    marks.extend(
        [
            f'<path d="M{x} 134v168" stroke="{RUST}" stroke-width="1.5" stroke-dasharray="4 4"/>',
            label(
                30,
                340,
                "In trial 05 the call returned in time. In trial 14 it began after the deadline.",
                19,
            ),
        ]
    )
    return drawing(
        "Two ways to miss the receiver deadline",
        "Trial 05, release 67 returned before the deadline but validated late. "
        "Trial 14, release 618 entered the controller after the deadline.",
        368,
        marks,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the two published figures")
    args = parser.parse_args()
    for name, render in [("services.svg", services), ("deadlines.svg", deadlines)]:
        path = HERE / name
        content = render()
        if args.write:
            path.write_bytes(content)
        elif content != path.read_bytes():
            raise SystemExit(f"{name} differs from the retained evidence")
        print(name, "written" if args.write else "verified")


if __name__ == "__main__":
    main()
