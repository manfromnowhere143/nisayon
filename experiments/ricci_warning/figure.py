"""Compare requests one period apart at their first different left support decision."""

from nisayon.engine.contact_rules import require, same

from ..ricci_state.figures import INK, MUTED, TEAL, drawing, label
from ..ricci_timing.review import checked
from . import pins
from .cases import DATA, HERE


def pairs():
    rows = checked(DATA / "response.json", pins.RESPONSE)
    grid = checked(DATA / "windows/index.json", pins.WINDOWS)
    plan = checked(DATA / "windows/plan.json", grid["plan"])
    for name in ("2D-1", "5D-1", "7D-1"):
        a, b = (r for r in rows if r["name"] == name)
        t = a["transfer"]
        same([a["tick"], b["tick"], b["transfer"]], [t, t + 1, t], "different requests")
        j = min(set(a["unreliable"]) ^ set(b["unreliable"]))
        values = []
        for r in (a, b):
            i = plan["tasks"].index([name, r["tick"], "seat"])
            item = checked(DATA / f"windows/{i:03}.json", grid["trials"][i])["result"]
            same(r["history"], item["history"], "wrong trajectory")
            require(j - 1 not in r["unreliable"], "different hysteresis threshold")
            require(j - t >= 2, "premature response")
            load = r["load_N"][j - t]
            same(load > 5, j not in r["unreliable"], "different support test")
            values.append((load, item["measured"]["outcome"] == "supported"))
        yield name, t, j, values


def chart():
    def x(load):
        return round(470 + 122 * (load - 5), 2)

    def marker(at, y, earlier):
        if earlier:
            return f'<circle cx="{at}" cy="{y}" r="8" fill="{INK}"/>'
        return (
            f'<rect x="{at - 7}" y="{y - 7}" width="14" height="14" '
            f'fill="white" stroke="{TEAL}" stroke-width="4"/>'
        )

    marks = [
        label(
            30,
            79,
            "Left foot load at the first sample where the two support decisions differ.",
            20,
            MUTED,
        ),
        marker(39, 119, True),
        label(58, 126, "Request at transfer", 19),
        marker(270, 119, False),
        label(291, 126, "Request 20 ms later", 19, TEAL),
        label(30, 183, "Block", 18, MUTED),
        label(129, 183, "Job", 18, MUTED, center=True),
        label(855, 183, "Finished", 18, MUTED, center=True),
    ]
    for value in range(3, 8):
        color = INK if value == 5 else MUTED
        marks.append(label(x(value), 183, f"{value} N", 18, color, center=True, bold=value == 5))
        line = MUTED if value == 5 else "#dce5eb"
        marks.append(f'<path d="M{x(value)} 197 v187" stroke="{line}" stroke-width="2"/>')
    for i, (name, _, tick, values) in enumerate(pairs()):
        y = 230 + i * 61
        (a, first), (b, second) = values
        require(first != second, "no unique completion")
        marks.extend(
            [
                label(50, y + 7, name[0], 21, center=True),
                label(129, y + 7, str(tick), 19, center=True),
                f'<path d="M{x(a)} {y} H{x(b)}" stroke="#92a9b6" stroke-width="3"/>',
                marker(x(a), y, True),
                marker(x(b), y, False),
                label(
                    855,
                    y + 7,
                    "At transfer" if first else "Later",
                    19,
                    INK if first else TEAL,
                    bold=True,
                    center=True,
                ),
            ]
        )
        for v, color in ((a, INK), (b, TEAL)):
            marks.append(
                label(x(v) + (37 if v > 5 else -37), y + 6, f"{v:.2f}", 17, color, center=True)
            )
    marks.extend(
        [
            label(
                30,
                422,
                "From reliable contact the estimator requires more than 5 N and a velocity check.",
                19,
                MUTED,
            ),
            label(
                30, 455, "G1 simulation with full PIQP and one late reply in each block.", 19, MUTED
            ),
        ]
    )
    return drawing(
        "When did the 2 mm correction work?",
        "Requesting at transfer finished blocks 2 and 5. Waiting one more cycle finished block 7. Each pair crosses the 5 N threshold.",
        485,
        marks,
    )


if __name__ == "__main__":
    (HERE / "load.svg").write_bytes(chart())
