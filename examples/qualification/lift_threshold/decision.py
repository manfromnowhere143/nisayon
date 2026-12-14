"""An ordinary set comparison using only contemporaneous direct Lift trials.

Given already validated full records, ignore the search, its path intervals
and its answers. Check each claimed possibility with half-open integer bounds.
A reading affects the one-time choice only. It never perturbs the robot.
"""

import argparse
import json
from fractions import Fraction
from pathlib import Path

from nisayon.engine.io import decode_json
from nisayon.engine.lift_regions import _require, _Study
from nisayon.qualification.bundle import _read_bundle

from . import ordinary

SCHEMA = "nisayon.lift_threshold.observation.v1"
PLAN = "14a15fc543df29c2ca684fb93007585755d56add82672794a6c63fb884035739"


class Panel:
    def __init__(self, records):
        base = {r["seed"]: r for r in records if r["mode"] == "always"}
        if set(base) != set(range(220000, 220032)) or len({r["context"] for r in records}) != 1:
            raise ValueError("missing panel or mixed installations")
        self.x = {s: Fraction(r["rows"][0][0][0]) for s, r in base.items()}
        self.good = {s: set() for s in base}
        self.bad = {s: [] for s in base}
        counts = {s: ordinary.trace(r) for s, r in base.items()}
        misses = [s for s, c in counts.items() if not c[2]]
        if len(misses) != 1:
            raise ValueError("expected a single baseline miss")
        self.pivot = misses[0]
        self.count = len(records)
        if len({(r["seed"], r["threshold"]) for r in records}) != self.count:
            raise ValueError("repeated request")
        for r in records:
            s = r["seed"]
            if r["reset"] != base[s]["reset"] or r["rows"][0] != base[s]["rows"][0]:
                raise ValueError("different first step")
            if r["mode"] == "always":
                r = dict(r, mode="direct", threshold=0.0)
            if r["mode"] != "direct":
                raise ValueError("only direct observations can confirm the result")
            trial = ordinary.trace(r)
            if ordinary._admissible(trial, counts[s]):
                if s == self.pivot and trial[4] >= counts[s][4]:
                    raise ValueError("no strict saving")
                self.good[s].add(r["threshold"])
            else:
                self.bad[s].append(trial[:2])

    def common(self, seeds):
        if not seeds:
            return {"status": "incompatible_reading"}
        # Use exact shared observations for a positive result. Missing
        # executions may leave gaps. Only observed failures exclude a range.
        shared = set.intersection(*(self.good[s] for s in seeds))
        if shared:
            return {"status": "witness", "threshold": min(shared)}
        through = 0
        for start, end in sorted(interval for s in seeds for interval in self.bad[s]):
            if start > through:
                break
            through = max(end, through)
        if through == ordinary.END:
            return {"status": "no_common_setting"}
        return {"status": "unresolved"}

    def decide(self, reading: Fraction, error: Fraction):
        if not isinstance(reading, Fraction) or not isinstance(error, Fraction):
            raise ValueError("use exact rational inputs")
        if error < 0:
            raise ValueError("expected nonnegative error")
        possible = sorted(s for s, x in self.x.items() if abs(reading - x) <= error)
        return dict(
            reading=str(reading), error=str(error), possible=possible, **self.common(possible)
        )

    def boundary(self):
        # Every nonempty compatible set has a smallest and largest
        # observation. Bringing both to their midpoint realizes precisely
        # that set at the least possible radius. Include non-pivot blocks.
        values = sorted(set(self.x.values()))
        candidates = sorted(((b - a) / 2, (a + b) / 2) for a in values for b in values if a <= b)
        unresolved = None
        witnesses = 0
        for error, center in candidates:
            result = self.decide(center, error)
            if result["status"] == "no_common_setting":
                if unresolved is not None and unresolved < error:
                    break
                return {**result, "checked_witnesses": witnesses}
            if result["status"] == "witness":
                witnesses += 1
            elif unresolved is None:
                unresolved = error
        return {"status": "unresolved"}


def direct(path, pin):
    """Restricted review. Trust the caller's archive pin, ignore the saved verdict and search."""
    index, data, sha = _read_bundle(path, schema=SCHEMA, identity_field="protocol_sha256")
    _require(sha == pin and index["protocol_sha256"] == PLAN, "wrong observation evidence")
    selected = {
        k: v
        for k, v in data.items()
        if k == "evidence/identity.json" or k.startswith("evidence/confirm/")
    }
    study = _Study(selected)
    study.phase("confirm")
    count = decode_json(selected["evidence/confirm/completed.json"])["calls"]
    _require(type(count) is int and 32 <= count <= 160, "invalid direct panel size")
    for i in range(count):
        start = decode_json(selected[f"evidence/confirm/{i}.start.json"])
        if i < 32:
            study.episode("confirm", str(i), 220000 + i, "always", None)
        else:
            seed = start["seed"]
            _require(type(seed) is int and 220000 <= seed < 220032, "unexpected reset")
            study.episode("confirm", str(i), seed, "direct", start["threshold"])
    study.finish()
    return Panel(study.records)


def _number(raw):
    try:
        return Fraction(raw)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("expected an exact fraction or decimal") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--reading", type=_number)
    parser.add_argument("--error", type=_number)
    args = parser.parse_args()
    if (args.reading is None) != (args.error is None) or (
        args.error is not None and args.error < 0
    ):
        parser.error("supply a reading and a nonnegative error together")
    try:
        panel = direct(args.bundle, args.sha256)
    except (KeyError, TypeError, IndexError, ValueError, OSError) as exc:
        parser.error(f"cannot verify direct trials ({exc})")
    result = panel.boundary() if args.reading is None else panel.decide(args.reading, args.error)
    print(
        json.dumps(
            {
                "sha256": args.sha256,
                "trials": panel.count,
                "scope": "direct checks only, simulated Lift, 32 exposed resets, copied scalar",
                "deployment_decision": "unresolved",
                **result,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
