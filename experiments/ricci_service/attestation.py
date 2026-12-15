"""Expand the fixed sensor calendar only when a verified native replay attests every field."""

from dataclasses import asdict, dataclass

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import digest, file_digest

from ..ricci_timing.review import checked
from .records import HERE

REPLAY = "9ec1c8cc8ef83f1320e1f585c2e9596a53f2803b65f68ce09b7b39c0346ccac5"


@dataclass(frozen=True, slots=True)
class Stamp:
    tick: int
    acquired_s: float
    delivered_s: float
    valid: tuple[bool, ...]


def expand(row, sha, result):
    same(
        [row["packet"], row["ticks"], row["outcome"]],
        [sha, result["ticks"], result["outcome"]],
        "unrelated replay",
    )
    samples = [None]
    for j in range(1, row["ticks"]):
        acquired = (j - 1) * 0.020 + 8 * 0.002
        samples.append(Stamp(j * 10 - 2, acquired, acquired + 0.004, (True,) * 4))
    same(
        digest([None] + [asdict(s) for s in samples[1:]]), row["samples"], "unknown sensor calendar"
    )
    return tuple(samples)


def recover(study, trial, sha, result):
    if study == "N126":
        from .pins import MEASURED_REPLAY

        path, expected = "measured_replay.json", MEASURED_REPLAY
    else:
        path, expected = "replay.json", REPLAY
    witness = checked(HERE / "evidence" / path, expected)
    for name, code in witness["sources"].items():
        same(file_digest(HERE / name), code, "changed replay source")
    rows = [r for r in witness["trials"] if r["study"] == study and r["trial"] == trial]
    require(len(rows) == 1, "missing or ambiguous replay")
    return expand(rows[0], sha, result)
