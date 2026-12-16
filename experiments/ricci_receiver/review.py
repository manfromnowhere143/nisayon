"""Rebuild the predeclared score, then attach timing diagnostics and calendar matches."""

from collections import Counter
from datetime import datetime
from itertools import product
from pathlib import Path

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest

from ..ricci_service.pins import SCREEN
from ..ricci_timing.review import checked
from .omission import SCHEDULES, reference
from .protocol import BLOCKS, CONDITIONS, COUNT, DATA, HERE, ROUTES, sources
from .reader import Archive, clocks
from .score import evaluate


def without_cost(record):
    return {k: v for k, v in record.items() if k not in ("wall_ns", "task_cpu_ns", "cpu_ns")}


def calendar(data):
    same(data["plan"], file_digest(HERE / "CALENDAR.md"), "different diagnostic plan")
    same(data["program"], file_digest(HERE / "omission.py"), "calendar code")
    same(data["sources"], digest(sources()), "changed runtime")
    same(data["reference"], SCREEN, "changed control")
    groups = data["groups"]
    same([g["block"] for g in groups], BLOCKS, "missing diagnostic reset")
    for g in groups:
        same([r["schedule"] for r in g["trials"]], SCHEDULES, "schedule coverage")
        for r, old in zip(g["trials"][:2], reference(g["block"]), strict=True):
            for k in ("history", "measured", "fallback", "vetoes", "initial"):
                same(r[k], old[k], "different N126 control")
    return {g["block"]: g["trials"] for g in groups}


def totals(rows):
    grid = []
    for condition, route in product(CONDITIONS, ROUTES):
        group = [r for r in rows if r["challenge"] == condition and r["route"] == route]
        same(sorted(r["block"] for r in group), BLOCKS, "unbalanced assignments")
        reached = [r["focus"] for r in group if r["focus"]]
        grid.append(
            dict(
                challenge=condition,
                route=route,
                trials=[r["trial"] for r in group],
                focus=Counter(f["choice"] for f in reached),
                ready=sum(f["choice"] != "none" for f in reached),
                reached=len(reached),
                empty=sum(len(r["empty"]) for r in group),
                task=sum(r["task"] for r in group),
                joint=sum(r["joint"] for r in group),
                outcomes=Counter(r["measured"]["outcome"] for r in group),
            )
        )
    return grid


def power_windows(study, host):
    """After acquisition, cross-check the original file times against coarse sleep records."""
    same(host["index"], study.index, "different clock record")
    same([w["trial"] for w in host["windows"]], list(range(COUNT)), "host coverage")
    spans = []
    for start, end in zip(host["events"][::2], host["events"][1::2], strict=True):
        require(start[1] == "Sleep" and end[1] in ("DarkWake", "Wake"), "malformed power record")
        a, b = (
            int(datetime.strptime(s[0], "%Y-%m-%d %H:%M:%S %z").timestamp()) for s in (start, end)
        )
        require(a <= b, "invalid power transition")
        spans.append((a * 10**9, (b + 1) * 10**9))
    gaps = {}
    for w, r in zip(host["windows"], study.records, strict=True):
        i = w["trial"]
        begin = checked(study.folder / f"{i:02}.start.json", r["start"])
        same(w["monotonic_ns"], r["stop"] - begin["at"], "clock duration")
        x, y = w["start_mtime_ns"], w["done_mtime_ns"]
        require(x <= y, "invalid file chronology")
        if any(x < b and y >= a for a, b in spans):
            gaps[str(i)] = y - x - w["monotonic_ns"]
    return gaps


def assess(archive, diagnostic=None, host=None):
    additional = []

    def packets():
        for i in range(COUNT):
            packet, _ = archive.read(i)
            additional.append(clocks(packet))
            yield packet

    result = evaluate(packets())
    rows = result["trials"]
    for r, detail, w in zip(rows, additional, archive.witness["trials"], strict=True):
        same(r["empty"], [item["tick"] for item in detail["empty"]], "empty edge mismatch")
        r["timing"] = detail
        r["history"] = w["history"]
    result.update(
        index=archive.study.index,
        grid=totals(rows),
        reconstructed=len(rows),
        ticks=sum(r["measured"]["ticks"] for r in rows),
        advance=result["advance_if_reconstructed"],
    )
    if diagnostic is not None:
        groups = calendar(diagnostic)
        for r in rows:
            hits = [v for v in groups[r["block"]] if v["history"] == r["history"]]
            for hit in hits:
                same(hit["measured"], r["measured"], "task verdict differs on matching history")
            r["matching_histories"] = [hit["schedule"] for hit in hits]
    if host is not None:
        gaps = power_windows(archive.study, host)
        result["power_overlap_excess_ns"] = gaps
        # Sensitivity only. The frozen decision and paired comparisons retain all attempts.
        clean = [r for r in rows if str(r["trial"]) not in gaps]
        result["outside_power_windows"] = dict(
            attempts=len(clean),
            task=sum(r["task"] for r in clean),
            joint=sum(r["joint"] for r in clean),
        )
    return result


def followup(archive):
    from ..ricci_service.pins import RESOLUTION
    from .pins import LOSSES, REFINE

    losses = checked(DATA / "losses.json", LOSSES)
    same(losses["index"], archive.study.index, "schedule source")
    same(losses["packet"], archive.study.records[9]["packet"], "loss episode")
    same(losses["reference"], SCREEN, "changed historical benchmark")
    same(losses["plan"], file_digest(HERE / "LOSSES.md"), "different losses plan")
    same(losses["program"], file_digest(HERE / "losses.py"), "different losses code")
    same(
        losses["groups"][0]["trials"][-1]["history"],
        archive.witness["trials"][9]["history"],
        "different stop",
    )
    fine = checked(DATA / "refine.json", REFINE)
    same(fine["program"], file_digest(HERE / "refine.py"), "different refinement")
    same(fine["probe"], file_digest(HERE.parent / "ricci_service/resolution.py"), "different probe")
    same([fine["control"], fine["losses"]], [RESOLUTION, LOSSES], "different comparison")
    return losses, fine


def published():
    from .pins import ASSESSMENT, CALENDAR, HOST

    archive = Archive.published()
    followup(archive)
    result = assess(
        archive, checked(DATA / "calendar.json", CALENDAR), checked(DATA / "host.json", HOST)
    )
    same(result, checked(DATA / "assessment.json", ASSESSMENT), "score changed")
    return result


def check_repeat(replay: Path, diagnostic: Path, losses: Path, refine: Path):
    """Only the duration of recomputation is allowed to change."""
    from .pins import CALENDAR, LOSSES, REFINE, REPLAY

    for new, name, sha in (
        (replay, "replay", REPLAY),
        (diagnostic, "calendar", CALENDAR),
        (losses, "losses", LOSSES),
        (refine, "refine", REFINE),
    ):
        retained = checked(DATA / (name + ".json"), sha)
        require(not new.samefile(DATA / (name + ".json")), "supply a separate reconstruction")
        fresh = checked(new, file_digest(new))
        same(sorted(fresh), sorted(retained), "different replay fields")
        same(without_cost(fresh), without_cost(retained), f"different {name} content")
