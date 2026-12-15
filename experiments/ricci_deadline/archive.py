"""Three ways to share one serial worker with a deferrable archive check."""

from hashlib import sha256
from time import monotonic_ns as clock
from time import thread_time_ns

from nisayon.engine.contact_rules import require, same

from ..ricci_boundary import pins as boundary
from ..ricci_state import pins, study
from ..ricci_timing.contract import PERIOD
from ..ricci_timing.review import checked
from .diagnose import MS

RULES = ("batch", "fixed", "budget")
LIMIT = 16 * PERIOD
FILES = 106


def catalogue():
    old = study.BOUNDARY / "evidence"
    for folder, pin in (
        (old, boundary.INDEX),
        (old / "messages", boundary.MESSAGES),
        (study.HERE / "evidence/panel", pins.PANEL),
    ):
        for i, expected in enumerate(checked(folder / "index.json", pin)["trials"]):
            yield (folder / f"{i:02}.json.gz").read_bytes(), expected


def more(rule, n, elapsed):
    """Yield between files. The first file always makes progress."""
    if rule == "fixed":
        return n < 8
    if rule == "budget":
        return elapsed < PERIOD - 6 * MS
    require(rule == "batch", "unknown service rule")
    return True


class Archive:
    def __init__(self, rule, arrival, files):
        require(rule in RULES, "unknown service rule")
        self.rule = rule
        self.arrival = arrival
        self.files = files
        self.entries = []

    def advance(self, tick, target):
        if self.arrival is None or tick < self.arrival:
            return
        n = 0
        while len(self.entries) < len(self.files):
            data, expected = self.files[len(self.entries)]
            start = clock()
            cpu = thread_time_ns()
            actual = sha256(data).hexdigest()
            same(actual, expected, "archive corruption")
            cpu = thread_time_ns() - cpu
            end = clock()
            self.entries.append([tick, start, end, cpu, actual])
            n += 1
            if not more(self.rule, n, end - target):
                return
