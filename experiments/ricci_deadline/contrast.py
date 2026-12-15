"""Post hoc checks on the clock-only comparator and the closest pair of calls."""

from argparse import ArgumentParser

from ..ricci_state.figures import INK, MUTED, TEAL, drawing, label
from ..ricci_timing.review import checked
from .diagnose import MS
from .sharing import DIAGNOSIS, HERE


def calls():
    rows = checked(HERE / "evidence/diagnosis.json", DIAGNOSIS)["probes"]
    return [p for p in rows if p["label"] in ("wait", "cpu") and p["exposed"]]


def distance(a, b):
    return abs(a["sample"]["elapsed"] - b["sample"]["elapsed"])


def nearest(rows):
    """Give this exploratory comparator the two possible classes and train on the other reset."""
    mistakes = []
    for row in rows:
        other = (p for p in rows if p["trial"] // 2 != row["trial"] // 2)
        peer = min(other, key=lambda p: distance(row, p))
        if peer["label"] != row["label"]:
            mistakes.append((row["trial"], row["tick"]))
    return mistakes


def closest(rows):
    pairs = ((a, b) for a in rows if a["label"] == "wait" for b in rows if b["label"] == "cpu")
    return min(pairs, key=lambda p: distance(*p))


def chart(rows):
    marks = [
        label(
            30,
            79,
            "The closest elapsed times among eight injected waits and eight CPU workloads.",
            19,
            MUTED,
        ),
        label(30, 125, "Injected delay", 17, MUTED),
        label(760, 125, "CPU time", 17, MUTED, center=True),
        label(881, 125, "Elapsed", 17, MUTED, center=True),
    ]
    for i, p in enumerate(closest(rows)):
        y = 164 + i * 77
        sample = p["sample"]
        cpu = sample["cpu"] / MS
        elapsed = sample["elapsed"] / MS
        marks.extend(
            [
                label(30, y, "Wait" if i == 0 else "Computation", 21, INK, bold=True),
                label(30, y + 24, f"Trial {p['trial']:02} · tick {p['tick']}", 16, MUTED),
                f'<rect x="190" y="{y - 10}" width="{elapsed * 15:.3f}" height="30" fill="#c3d4df"/>',
                f'<rect x="190" y="{y - 10}" width="{cpu * 15:.3f}" height="30" fill="{TEAL}"/>',
                label(760, y + 12, f"{cpu:.2f} ms", 20, TEAL, bold=True, center=True),
                label(881, y + 12, f"{elapsed:.2f} ms", 20, INK, bold=True, center=True),
            ]
        )
    marks.extend(
        [
            f'<rect x="31" y="300" width="18" height="14" fill="{TEAL}"/>',
            label(59, 314, "Controller thread CPU", 18, TEAL, bold=True),
            '<rect x="311" y="300" width="18" height="14" fill="#c3d4df"/>',
            label(340, 314, "Remaining elapsed time", 18, MUTED),
            label(
                31,
                354,
                "Each bar is a duration breakdown. The clocks cannot identify why a thread stopped running.",
                18,
            ),
        ]
    )
    return drawing(
        "Two controller calls took about 32 ms",
        "In the two G1 simulations the controller thread used much less CPU during the injected wait. The gray remainder has no assigned cause.",
        382,
        marks,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    rows = calls()
    print("Elapsed-only nearest-neighbor errors (trial, tick)", nearest(rows))
    path = HERE / "clocks.svg"
    if parser.parse_args().write:
        path.write_bytes(chart(rows))
    elif path.read_bytes() != chart(rows):
        raise SystemExit("published diagram has changed")
