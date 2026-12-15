"""Check the service study without a simulator. Optionally compare a fresh reconstruction."""

import argparse
import json
from collections import Counter
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import decode_json, file_digest

from ..ricci_timing.review import checked
from . import audit, pins, report
from .attestation import REPLAY
from .reader import STUDIES, read
from .records import HERE, enrollment

BASE = HERE / "evidence"


def load_panel(name, pin, repeat=None):
    folder = BASE / name
    index = checked(folder / "index.json", pin)
    plan = checked(folder / "plan.json", index["plan"])
    for path, expected in plan["files"].items():
        same(file_digest(HERE / path), expected, "different experiment inputs")
    if repeat is not None:
        other = repeat / name
        second = decode_json((other / "index.json").read_bytes())
        rerun = checked(other / "plan.json", second["plan"])
        # The free space and CPU/wall time are observations of the new host.
        for data in (plan, rerun):
            require(data.pop("free") >= (96 if name == "screen" else 64) << 20, "free space")
        same(rerun, plan, "different assignments")
        same(index["files"], second["files"], "different reconstructed panel")
        for key, sha in index["files"].items():
            same(file_digest(other / key), sha, "different reconstruction")
    return {key: checked(folder / key, sha) for key, sha in index["files"].items()}


def panels(repeat=None):
    screen = load_panel("screen", pins.SCREEN, repeat)
    fine = load_panel("resolution", pins.RESOLUTION, repeat)
    totals = {}
    for step in (2, 1):
        for arm, count in (("A", 24), ("D", 12)):
            rows = [
                r
                for group in screen.values()
                for r in group
                if r["policy"] == arm and r["step_ms"] == step
            ]
            same(len(rows), count, "missing treatment")
            totals[f"{step}ms-{arm}"] = dict(
                outcomes=Counter(r["measured"]["outcome"] for r in rows),
                interventions=Counter(r.get("exposure", "reference") for r in rows),
                ticks=sum(r["measured"]["ticks"] for r in rows),
            )
    by_step = {}
    for us in (2000, 1000, 500, 250):
        data = fine[f"{us}.json"]
        rows = data["rows"]
        same(rows["immediate"]["request"], 32, "different recognition time")
        if us >= 1000:
            for ref, key in zip(
                screen[f"{us // 1000}-7A-0-600.json"][:2], ("timely", "loss"), strict=True
            ):
                for field in ("initial", "history", "measured", "fallback"):
                    same(rows[key][field], ref[field], "different A reconstruction")
        by_step[us] = {key: r["measured"]["outcome"] for key, r in rows.items()}
    case = fine["1000.json"]["rows"]
    same(case["loss"]["history"], case["immediate"]["history"], "unexpected effect")
    same(case["immediate"]["effective"], None, "landing target became available")
    terminal = []
    for j in ("348", "349", "350"):
        event = case["loss"]["exceptions"][j]
        (row,) = event["failed_rows"]
        same(
            [row["joint"], row["tolerance"], event["first"]["status"]],
            ["right_ankle_roll_joint", 0.001, "solved"],
            "changed assessment",
        )
        same(row["error"] / row["tolerance"], event["first"]["ratio"], "different constraint ratio")
        require(row["error"] > row["tolerance"], "qualified row")
        terminal.append(event["first"]["ratio"])
    return dict(screen=totals, resolution=by_step, terminal_ratios=terminal)


def compare_replay(name, pin, repeat):
    expected = checked(BASE / name, pin)
    if repeat is not None:
        rerun = decode_json((repeat / name).read_bytes())
        for field in ("sources", "trials"):
            same(rerun[field], expected[field], "different native replay")
    return expected["trials"]


def interrupted_a():
    jobs = []
    for n in ("N124", "N125"):
        _, entries = enrollment(n, *STUDIES[n])
        for spec, _ in entries:
            if spec["policy"] != "A":
                continue
            service = read(n, spec["trial"], sensors="attested")
            if service.outcome != "unresolved":
                continue
            for r in service.rows[-3:]:
                same(r.selection, "backup", "unexpected terminal selection")
                age = None if r.job is None else r.job.solver_entry_ns - r.target_ns
                jobs.append(
                    dict(
                        study=n,
                        trial=spec["trial"],
                        tick=r.tick,
                        dispatch=r.dispatch,
                        before_solve_ns=age,
                        backup=r.backup.readiness,
                    )
                )
    return jobs


def verify(repeat=None):
    histories = compare_replay("replay.json", REPLAY, repeat)
    histories += compare_replay("measured_replay.json", pins.MEASURED_REPLAY, repeat)
    enrolled = {
        (n, i) for n, paths in STUDIES.items() for i in range(len(enrollment(n, *paths)[1]))
    }
    same(sorted((r["study"], r["trial"]) for r in histories), sorted(enrolled), "missing replay")
    shadow = audit.report()
    same(shadow, checked(BASE / "shadow.json", pins.SHADOW_AUDIT), "shadow disagrees")
    observation = report.review()
    same(observation, checked(BASE / "diagnostic.json", pins.DIAGNOSTIC), "timing disagrees")
    twin = checked(BASE / "encoder.json", pins.ENCODER)
    same(twin["rows"][0]["shadow"], twin["rows"][1]["shadow"], "invalid data used")
    if repeat is not None:
        same(decode_json((repeat / "encoder.json").read_bytes()), twin, "different encoder twin")
    rows = [row for study in shadow["groups"].values() for row in study]
    flags = Counter(status for r in rows for _, status in r["unqualified"])
    backups = sum(r["selected"].get("backup", 0) for r in rows)
    return dict(
        histories=len(rows),
        intervals=sum(r["ticks"] for r in rows),
        backup_after_startup=dict(ready=backups - sum(flags.values()), **flags),
        terminal_a=interrupted_a(),
        diagnostic_pass=observation["diagnostic_pass"],
        **panels(repeat),
        promotion=observation["promotion"],
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repeat", type=Path, help="Directory with separately regenerated evidence")
    print(json.dumps(verify(cli.parse_args().repeat), indent=2))
