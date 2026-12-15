"""Rebuild or check the README plots from the public development records."""

import argparse
import gzip
import hashlib
import json
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIFT = HERE.parent / "verification-2026-12-15"
PAIRED = HERE.parent / "paired-2026-12-15"
INK, MUTED, TEAL, RUST = "#132f46", "#405e72", "#08766e", "#a44223"


class Plot:
    def __init__(self, height, title, description):
        self.svg = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="960" '
            f'height="{height}" viewBox="0 0 960 {height}" role="img" '
            'aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title>',
            f'<desc id="desc">{escape(description)}</desc>',
            '<g font-family="Arial, Helvetica, sans-serif" font-variant="tabular-nums">',
        ]
        self.box(0, 0, 960, height, "#f5f8fa")
        self.text(32, 47, title, 30, bold=True)

    def box(self, x, y, w, h, color, radius=0, stroke="none"):
        self.svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" '
            f'rx="{radius}" stroke="{stroke}" stroke-width="2"/>'
        )

    def text(self, x, y, label, size=18, color=INK, *, bold=False, anchor="start"):
        self.svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">'
            f"{escape(label)}</text>"
        )

    def bytes(self):
        return ("\n".join([*self.svg, "</g>", "</svg>"]) + "\n").encode()


def early_lifts():
    archive = LIFT / "development/rows.jsonl.gz"
    protocol = json.loads((PAIRED / "protocol.json").read_bytes())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != protocol["n115_data_sha256"]:
        raise ValueError("development archive differs from N116")
    ordered = json.loads((LIFT / "frame.json").read_bytes())["order"]
    if sorted(ordered) != list(range(8, 128)) or ordered[:32] != list(range(96, 128)):
        raise ValueError("unexpected reset assignment")
    with gzip.open(archive) as source:
        records = [json.loads(line) for line in source]
    rows = {(r["block"], r["case"]): r for r in records}
    if len(rows) != 2040 or len(records) != len(rows):
        raise ValueError("missing or repeated development runs")
    for block in ordered[32:] + ordered[:32]:
        a, b = (rows[block, case] for case in ("base", "normalization-1"))
        if any(a[k] != b[k] for k in ("seed", "initial")):
            raise ValueError(f"unmatched reset {block}")
        yield tuple(max(r["heights"][:50]) > 0.84 for r in (a, b))


def probe():
    pairs = list(early_lifts())
    kept, missed, lost = (True, True), (False, False), (True, False)
    parts = (pairs[:8], pairs[8:88], pairs[88:])
    counts = [tuple(part.count(k) for k in (kept, missed, lost)) for part in parts]
    if counts != [(7, 1, 0), (68, 6, 6), (26, 5, 1)]:
        raise ValueError("revisit the paired counts and interpretation")
    p = Plot(
        520,
        "The eight sampled resets missed six losses in the archive",
        "Each tile compares one reset before and after the change. The first column "
        "is the probe. Six other archive resets and one of the 32 required resets "
        "lost an early lift. No reset gained one.",
    )
    p.text(
        32,
        80,
        "One tile per paired reset   /   Cube above 0.84 m within the first 50 actions",
        19,
        MUTED,
    )
    p.box(24, 104, 178, 302, "#e2ebf0", 12)
    p.text(113, 140, "8 sampled", 20, bold=True, anchor="middle")
    p.text(456, 140, "80 other archive resets", 20, bold=True, anchor="middle")
    p.text(825, 140, "32 required", 20, bold=True, anchor="middle")

    def tile(x, y, state):
        if state == kept:
            p.box(x, y, 32, 21, TEAL, 4)
        elif state == missed:
            p.box(x + 1, y + 1, 30, 19, "white", 3, "#73899b")
        else:
            p.box(x, y, 32, 21, RUST, 4)
            p.svg.append(
                f'<path d="M{x + 11} {y + 5}l10 11m0 -11l-10 11" '
                'stroke="white" stroke-width="2.5"/>'
            )

    for left, part in zip((97, 233, 742), parts, strict=True):
        for index, state in enumerate(part):
            column, row = divmod(index, 8)
            tile(left + 46 * column, 162 + row * 29, state)
    for x, label, color in [(113, "0 lost", INK), (456, "6 lost", RUST), (825, "1 lost", RUST)]:
        p.text(x, 438, label, 22, color, bold=True, anchor="middle")
    for x, state, label in [
        (38, kept, "101 early in both"),
        (353, missed, "12 late or missed in both"),
        (722, lost, "7 lost early lifts"),
    ]:
        tile(x, 473, state)
        p.text(x + 46, 490, label, 18)
    return p.bytes()


def rates():
    rows = json.loads((PAIRED / "paths.json").read_bytes())["rows"]
    cases = {r["name"]: r for r in rows}
    p = Plot(
        806,
        "How often did a good change earn acceptance?",
        "Four procedures per model, capped at 300 independent pairs. Only fixed, "
        "forced and group at 6 percent meet 80 percent correct. The right columns "
        "give unresolved percentages and total pairs consumed per correct decision.",
    )
    p.text(
        32,
        80,
        "100,000 paths per model   /   Target success 97%   /   No true loss on three retained checks",
        19,
        MUTED,
    )
    p.text(32, 128, "Procedure", 18, bold=True)
    p.text(202, 128, "Accepted", 18, bold=True)
    p.text(756, 128, "Unresolved", 18, bold=True, anchor="end")
    p.text(928, 128, "Pairs / correct", 18, bold=True, anchor="end")
    p.text(474, 128, "80% gate", 17, RUST, bold=True, anchor="middle")
    names = ("equal-6", "equal-12", "equal-18", "equal-shared")
    methods = {"fixed": "Fixed", "forced": "Forced stop", "group": "Group", "betting": "Betting"}
    for i, name in enumerate(names):
        r = cases[name]
        n = r["paths"]
        if (n, r["p_percent"], r["first_gap_pp"]) != (100000, 97, 0):
            raise ValueError(f"unexpected law for {name}")
        y = 161 + 151 * i
        endpoints = r["mode"]
        if (endpoints, r["q_percent"]) != (
            "shared" if name == "equal-shared" else "independent",
            (6, 12, 18, 12)[i],
        ):
            raise ValueError(f"unexpected endpoint structure for {name}")
        p.box(24, y - 21, 912, 28, "#e1ebf0", 4)
        p.text(
            32,
            y,
            f"{r['q_percent']}% disagreement   /   {endpoints} retained endpoints",
            18,
            MUTED,
            bold=True,
        )
        for j, (method, label) in enumerate(methods.items()):
            result = r["results"][method]
            if sum(result[k] for k in ("accept", "reject", "unresolved")) != n:
                raise ValueError(f"incorrect denominator in {name}, {method}")
            v = y + 32 + j * 28
            f = result["accept"] / n
            p.text(32, v, label)
            p.box(202, v - 13, 340, 12, "#dbe4ea", 2)
            p.box(202, v - 13, round(340 * f, 3), 12, TEAL if f >= 0.8 else "#446987", 2)
            p.box(473, v - 17, 2, 20, RUST)
            p.text(631, v, f"{f:.3%}", bold=True, anchor="end")
            p.text(756, v, f"{result['unresolved'] / n:.3%}", anchor="end")
            p.text(928, v, f"{result['pairs_per_correct']:,.1f}", anchor="end")
    p.text(
        32,
        783,
        "Pair counts include holds and wrong decisions. They exclude owner effort and integration.",
        18,
        MUTED,
    )
    return p.bytes()


def ceilings():
    bounds = json.loads((HERE.parent / "paired-limits-2026-12-15/bounds.json").read_bytes())
    rows = json.loads((PAIRED / "paths.json").read_bytes())["rows"]
    fixed = {r["name"]: r["results"]["fixed"]["accept"] for r in rows}
    p = Plot(
        434,
        "Could a different rule reach 80% with 300 pairs?",
        "The dot is the simulated acceptance of the fixed rule. The vertical bar "
        "is an analytical upper bound on the true power of any eligible test. "
        "At 12 and 18 percent disagreement even the upper bound falls short.",
    )
    p.text(
        32,
        80,
        "Same observations and null family   /   At most 5% false approval   /   Good-change models",
        19,
        MUTED,
    )
    p.text(32, 130, "Disagreement", 18, bold=True)
    x0, width = 228, 436
    gate = x0 + width * 0.8
    p.text(gate, 130, "80%", 17, RUST, bold=True, anchor="middle")
    for x, label in ((x0, "0%"), (x0 + width, "100%")):
        p.text(x, 130, label, 17, MUTED, anchor="middle")
    p.text(790, 130, "Fixed", 18, bold=True, anchor="end")
    p.text(929, 130, "Upper bound", 18, bold=True, anchor="end")
    scale = bounds["probability_scale"]
    records = [*bounds["independent_at_300"], bounds["shared_12_at_300"]]
    for i, row in enumerate(records):
        y = 168 + i * 51
        q = row["q"] // 10
        shared = i == 3
        count = fixed["equal-shared" if shared else f"equal-{q}"]
        if count != row["fixed_accepts_of_100000"] or q != (6, 12, 18, 12)[i]:
            raise ValueError("model or fixed count changed")
        p.text(32, y + 6, f"{q}%   " + ("shared" if shared else "independent"), 18)
        x = x0 + width * count / 100000
        cap = x0 + width * row["power_upper"] / scale
        p.box(x0, y - 2, width, 4, "#d6e0e7")
        p.box(round(x, 3), y - 3, round(cap - x, 3), 6, "#7aa7a8")
        p.box(round(x - 8, 3), y - 8, 16, 16, TEAL, 8)
        p.box(round(cap - 2, 3), y - 13, 4, 26, INK)
        p.text(790, y + 6, f"{count / 1000:.3f}%", 19, TEAL, bold=True, anchor="end")
        # The source is an upper bound. Never round it down for display.
        thousandths = (row["power_upper"] * 100000 + scale - 1) // scale
        p.text(929, y + 6, f"{thousandths / 1000:.3f}%", 19, bold=True, anchor="end")
    p.box(gate - 1, 146, 2, 198, RUST)
    p.box(32, 367, 15, 15, TEAL, 8)
    p.text(62, 381, "Fixed rule on 100,000 paths", 18)
    p.box(422, 361, 4, 25, INK)
    p.text(441, 381, "Upper bound for any eligible rule", 18)
    p.text(
        32,
        414,
        "A bound need not be attainable. The last row shares outcomes within each independent pair.",
        17,
        MUTED,
    )
    return p.bytes()


def ricci():
    """Show the full measured panel, preserving falls and incomplete histories."""
    path = HERE.parents[2] / "experiments/ricci_warning/evidence/development.json"
    data = path.read_bytes()
    if (
        hashlib.sha256(data).hexdigest()
        != "c7f91619dd0e3b10c0062dbef74593c830b62e7068b9f66331bf8d5e70e92777"
    ):
        raise ValueError("the N125 measured record differs from the reviewed comparison")
    rows = json.loads(data)["trials"]
    attempts = {(row["name"], row["rule"]): row for row in rows}
    groups = (("2D-1", "PIQP"), ("5D-1", "PIQP"), ("2A-1", "OSQP"))
    rules = (("original", "Unchanged"), ("immediate", "Immediate"), ("simple", "Warning"))
    if len(rows) != len(attempts) or len(rows) != len(groups) * len(rules):
        raise ValueError("incomplete or repeated N125 service")

    p = Plot(
        626,
        "Both responses finished the same two services",
        "Full PIQP fell after 476 and 462 intervals. Immediate action and a warning "
        "each completed both services. All three OSQP attempts stopped on timing losses.",
    )
    p.text(
        32,
        82,
        "Nine measured G1 simulations. Inspection ends after 800 intervals of 20 ms.",
        20,
        MUTED,
    )
    p.text(32, 138, "Controller", 18, MUTED)
    p.text(158, 138, "Response", 18, MUTED)
    p.text(790, 138, "Outcome", 18, MUTED)

    def x(tick):
        return round(300 + tick * 0.57, 2)

    for tick in range(0, 801, 200):
        p.text(x(tick), 138, str(tick), 18, MUTED, anchor="middle")
        p.box(x(tick), 152, 1, 364, "#cbd8e0")

    for i, (name, solver) in enumerate(groups):
        middle = 208 + 126 * i
        p.text(32, middle - 5, solver, 21, bold=True)
        p.text(32, middle + 20, f"Block {name[0]}", 18, MUTED)
        for j, (rule, label) in enumerate(rules):
            row = attempts[name, rule]
            y = middle + (j - 1) * 35
            n = row["ticks"]
            if row["measured"]["outcome"] == "supported" and n == 800:
                status, color = "Complete", TEAL
            elif "fall" in row["measured"]["violations"]:
                status, color = f"Fall · {n}", RUST
            elif row["measured"]["outcome"] == "unresolved" and row["end"] == "guard":
                status, color = f"Stop · {n}", MUTED
            else:
                raise ValueError("review the N125 outcome before plotting")
            p.text(158, y + 6, label, 18)
            p.box(x(0), y - 5, x(n) - x(0), 10, color)
            p.text(790, y + 6, status, 19, color, bold=True)
            effect = row["effective"]
            if effect and effect["applied_age"] is not None:
                # Issue and application are separated by one control interval.
                p.box(x(effect["tick"] + 1) - 2, y - 12, 4, 24, INK)

    p.box(33, 542, 4, 24, INK)
    p.text(51, 561, "First application of the command with the 2 mm correction", 19)
    p.text(
        32,
        597,
        "Timing losses stopped all three OSQP attempts. Their outcomes remain unresolved.",
        19,
        MUTED,
    )
    return p.bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without modifying files")
    args = parser.parse_args()
    for name, build in (
        ("probe", probe),
        ("rates", rates),
        ("ceilings", ceilings),
        ("ricci", ricci),
    ):
        dest = HERE / f"{name}.svg"
        data = build()
        if args.check:
            if dest.read_bytes() != data:
                sys.exit(f"figure differs from evidence: {dest.name}")
        else:
            dest.write_bytes(data)
        print(dest.name, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
