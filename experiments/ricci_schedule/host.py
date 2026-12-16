"""Retain only power transitions near acquisition and scoped runner receipts."""

import argparse
import re
import subprocess
from datetime import datetime
from pathlib import Path
from time import get_clock_info

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import decode_json, file_digest, write_json

from ..ricci_timing.review import checked
from .protocol import PHASES, phase_range

NS = 10**9
TRANSITION = re.compile(
    r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4})\s+(Sleep|DarkWake|Wake(?!\s+Requests\b))\s+"
)


def transitions(lines, low, high):
    for line in lines:
        if m := TRANSITION.match(line):
            stamp = int(datetime.strptime(m[1], "%Y-%m-%d %H:%M:%S %z").timestamp())
            if low // NS - 1 <= stamp <= high // NS + 1:
                yield [stamp, m[2]]


def capture(folder, index, receipts):
    data = checked(folder / "index.json", index)
    first = checked(folder / "00.start.json", data["trials"][0]["start"])
    sessions = []
    for j in range(len(PHASES)):
        run = decode_json((receipts / f"phase-{j}-run.json").read_bytes())
        same(run["label"], f"n128-phase-{j}", "different runner")
        same(
            run["command"][1:],
            ["-m", __package__ + ".record", str(folder), "--phase", str(j), "--pin", data["plan"]],
            "different acquisition",
        )
        same(run["process_status"], "completed", "interrupted acquisition")
        keys = (
            "id",
            "started_at",
            "ended_at",
            "wall_seconds",
            "process_status",
            "platform",
            "logs",
        )
        sessions.append(dict(phase=j, head=run["git"]["head"], **{k: run[k] for k in keys}))
    lines = subprocess.check_output(
        ["/usr/bin/pmset", "-g", "log"], text=True, errors="replace"
    ).splitlines()
    require(any(TRANSITION.match(line) for line in lines), "no readable power history")
    return dict(
        index=index,
        clock=get_clock_info("monotonic").implementation,
        source="pmset -g log, Sleep, DarkWake and Wake, one-second bins, one bin margin",
        sessions=sessions,
        events=list(transitions(lines, first["utc_ns"], data["trials"][-1]["utc_ns"])),
    )


def checks(host, study, p):
    same(host["index"], study.index, "unrelated power log")
    i = p["spec"]["trial"]
    record = study.records[i]
    start = checked(study.folder / f"{i:02}.start.json", record["start"])
    m = p["measurement"]
    a, b = start["utc_ns"], record["utc_ns"]
    first, last = m["utc_ns"]
    session = next(s for s in host["sessions"] if i in phase_range(s["phase"]))
    lo, hi = (
        int(datetime.fromisoformat(session[k]).timestamp() * NS) for k in ("started_at", "ended_at")
    )
    same(session["platform"], study.plan["native"]["platform"], "different observer platform")
    require(lo <= a <= first <= last <= b <= hi, "runner clock")
    overlap = [v for v in host["events"] if a < (v[0] + 1) * NS and b >= v[0] * NS]
    return dict(
        overlap=overlap,
        preflight=len(start["checks"]),
        idle=start["checks"][-1]["idle_percent"],
        post_idle=m["after"]["idle_percent"],
        free=start["free"],
        utc_minus_elapsed_ns=last - first - m["elapsed_ns"],
        full_attempt_ns=record["stop"] - start["at"],
        including_checks_ns=record["stop"] - start["checks"][0]["sample_ns"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("index")
    parser.add_argument("receipts", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    write_json(args.out, capture(args.folder, args.index, args.receipts))
    print(file_digest(args.out))
