"""Development cases disclosed by N124. The live block-7 stop stays unresolved."""

from pathlib import Path
from shutil import disk_usage

from nisayon.engine.contact_rules import require, same

from ..ricci_recovery import confirm, panel, pins
from ..ricci_timing.review import checked

HERE = Path(__file__).parent
DATA = HERE / "evidence"
MISSES = {2: 325, 5: 31, 7: 31}
MIB = 1 << 20


def capacity(path, minimum):
    free = disk_usage(path).free
    require(free >= minimum * MIB, f"free bytes {free} below acquisition allowance")
    return free


def cases():
    index = checked(confirm.BASE / "confirmation/index.json", pins.INDEX)
    panel.validate(index["plan"])
    return {
        (s["block"], s["policy"]): s | {"pressure": []}
        for s in panel.assignments(index["plan"])
        if s["block"] in MISSES
    }


def case(block, arm, late):
    return cases()[block, arm] | {"delay": [MISSES[block]] if late else []}


def crosscheck(block, arm, late, result):
    if block == 7:
        if not late:
            return
        old = checked(confirm.BASE / "sensitivity.json", pins.FIXED)["blocks"][block][
            "ABCD".index(arm)
        ]
    else:
        pairs = checked(confirm.BASE / "falls.json", pins.FALLS)["pairs"]
        old = next(
            r["late" if late else "on_time"]
            for r in pairs
            if r["late"]["policy"] == arm and r["late"]["block"] == block
        )
    for key in ("block", "policy", "delay", "history", "measured"):
        same(result[key], old[key], "N124 mismatch " + key)
