"""Draw the global primal test and the active ankle row on the original six jobs."""

from argparse import ArgumentParser

from nisayon.engine.contact_rules import require

from ..ricci_state.figures import MUTED, RUST, TEAL, drawing, label
from ..ricci_timing.review import checked
from . import confirm


def chart(records):
    def position(value):
        return 194 + 190 * value

    marks = [
        label(
            30,
            79,
            "Six distinct G1 proposals from the three interrupted services in N123.",
            19,
            MUTED,
        ),
        label(30, 123, "Trial / tick", 17, MUTED),
        label(position(1), 123, "Ankle limit", 17, TEAL, bold=True, center=True),
        label(position(3.28), 123, "OSQP primal limit", 17, MUTED, bold=True, center=True),
        label(position(1), 146, "1.00", 17, TEAL, center=True),
        label(position(3.28), 146, "≈ 3.28", 17, MUTED, center=True),
    ]
    ordered = sorted(records.values(), key=lambda row: row["jobs"][0])
    for index, item in enumerate(ordered):
        p = item["problem"]
        first, tick = item["jobs"][0]
        jobs = " + ".join(str(i) for i, _ in item["jobs"])
        rows = p["rows"]
        k = len(rows["matrix"]) - 18
        tolerance = rows["tolerance"][k]
        require(tolerance == 0.001, "different row tolerance")
        amount = (rows["lower"][k] - rows["candidate"][17]) / tolerance
        a = p["osqp"]
        require(abs(a["info"]["prim_res"] / tolerance - amount) < 1e-6, "different residual")
        limit = a["primal_threshold_bounds"][0] / tolerance
        require(3.28 < limit < 3.282 and 1 < amount < limit, "different limits")
        y = 178 + 41 * index + (12 if first == 15 else 0)
        end = position(amount)
        marks.extend(
            [
                label(30, y + 6, f"{jobs}   /   {tick}", 18),
                f'<line x1="194" y1="{y}" x2="{position(limit):.2f}" y2="{y}" stroke="#dce5eb" stroke-width="2"/>',
                f'<rect x="194" y="{y - 8}" width="190" height="16" fill="#abcfcf"/>',
                f'<rect x="384" y="{y - 8}" width="{end - 384:.2f}" height="16" fill="{RUST}"/>',
                label(end + 9, y + 6, f"{amount:.2f}", 17, RUST, bold=True),
            ]
        )
    for x, color in ((position(1), TEAL), (position(3.28), MUTED)):
        marks.append(
            f'<line x1="{x}" y1="156" x2="{x}" y2="417" stroke="{color}" stroke-width="2"/>'
        )
    marks.extend(
        [
            label(
                30,
                451,
                "Values are multiples of the right ankle roll tolerance of 0.001 rad/s².",
                18,
                MUTED,
            ),
            label(30, 479, "OSQP also checks the dual residual and the duality gap.", 18, MUTED),
        ]
    )
    return drawing(
        "The ankle bound was tighter than the global primal test",
        "All six ankle errors were between 1.64 and 2.99 times the row tolerance. The nominal global primal test allowed about 3.28 times that tolerance.",
        505,
        marks,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    from .pins import PROBLEMS

    data = chart(checked(confirm.BASE / "problems.json.gz", PROBLEMS))
    path = confirm.BASE.parent / "ankle.svg"
    if args.write:
        path.write_bytes(data)
    else:
        require(path.read_bytes() == data, "figure changed")
