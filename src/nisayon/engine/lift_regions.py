"""Data-only review of the bounded Lift command experiment. No simulator imports."""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

from nisayon.qualification.bundle import _read_bundle
from nisayon.qualification.models import fields

from .action_regions import check_path
from .assets import POLICY_SHA256
from .io import canonical_bytes, decode_json, digest

SCHEMA = "nisayon.lift_threshold.v1"
PROTOCOL = "1f5057c9c3594cbecdc5fdb5df6d07bceed6a0bfe39088c21932d04a5551ef2e"
SEEDS = (0, 3000, 3001)
GRID = tuple(i / 32 for i in range(17)) + (1.0, 2.0)
SOURCES = {
    "adapter": "db88b5c152efd24bfc773ece52009ee440c0c2d72329c916de347874b80fb9f2",
    "gate": "04dc4d1c382150bb6bc68c310df8f24252aca28de2d9a92e3c8ed9228c0cc418",
    "gripper": "a3760a8fc4599fa6f79914304b82466f3c1bda1a945943ca693bb57f00dc59eb",
    "algorithm": "c74971d3da941e01fe0cfe97b5aebc6cddb9b8f7dbe13c2947fb5063e5765f42",
    "lift": "e20d3dcf9d9edda71fd96a1420b75c52e9134d420265ee93d2560fe96e6561c1",
    "lock": "52e4f948f593dbe2a23bb2ab0a7403a37866a2ec531939791de7fbe35f49cc04",
    "task": "3e9569fd5bf2af714364de75faa68d60bfc085734ed4ef7f35290bcf90652270",
}


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _same(a, b, why):
    _require(canonical_bytes(a) == canonical_bytes(b), why)


def _pin(x, size=64):
    _require(isinstance(x, str) and re.fullmatch(f"[a-f0-9]{{{size}}}", x), "invalid identity")


def _time(x):
    _require(type(x) is int and 0 <= x < 2**63, "invalid duration")
    return x


def _context(identity, *, sources=SOURCES):
    expected = {
        "protocol": PROTOCOL,
        "policy": POLICY_SHA256,
        "policy_config": "53a888127ccc7279c2a9b9aa4daca4f30c20b8ced3b2bf699bf887a1a416018d",
        "environment": "a837074bd7ae0a0f167335c14816c607eaecd8a409faa29a7daba88bd48537aa",
        "torch": {"deterministic_algorithms": True, "threads": 1},
        "sources": sources,
    }
    fields(identity, {*expected, "dependencies"})
    _same({k: identity[k] for k in expected}, expected, "wrong protocol, policy or producer")
    deps = fields(
        identity["dependencies"],
        {"python", "platform", "implementation", "machine", "boundary", "packages"},
    )
    _require(isinstance(deps["packages"], list), "missing package identities")
    for field in ("python", "platform", "implementation", "machine", "boundary"):
        _require(isinstance(deps[field], str) and deps[field].strip(), "missing runtime identity")
    packages = {}
    for row in deps["packages"]:
        fields(row, {"name", "version", "installed_record_sha256"})
        k = row["name"]
        _require(isinstance(k, str) and k not in packages, "invalid package record")
        _pin(row["installed_record_sha256"])
        _require(isinstance(row["version"], str) and row["version"], "missing package version")
        packages[k] = row["version"]
    for k, v in {
        "mujoco": "3.2.7",
        "torch": "2.5.1",
        "numpy": "1.26.4",
        "robosuite": "1.4.1",
        "robomimic": "0.3.0",
    }.items():
        _require(packages.get(k) == v, "incompatible native runtime")
    return digest(identity)


def _trajectory(record):
    """Rescore the complete post-step trajectory, including the native strict limit."""
    _pin(record["reset"])
    rows = record["rows"]
    _require(isinstance(rows, list) and 1 <= len(rows) <= 60, "missing or excessive trajectory")
    for n, row in enumerate(rows, 1):
        _require(isinstance(row, list) and len(row) == 6, "invalid observation")
        _, _, _, height, t, stamp = row
        _pin(stamp)
        _require(type(height) is float and math.isfinite(height), "invalid height")
        _require(type(t) is float and abs(t - n * 0.05) <= 1e-9, "control clock mismatch")
        reached = height > 0.8 + 0.04
        _require(not reached or n == len(rows), "path beyond first completion")
    _require(reached or len(rows) == 60, "incomplete episode cannot decide a setting")
    return reached


def _measure(record):
    reached = _trajectory(record)
    rows = record["rows"]
    threshold = record["threshold"]
    if record["mode"] in ("always", "alternate"):
        threshold = 0.0 if record["mode"] == "always" else 2.0
    proposals, issued, sends = ([row[i] for row in rows] for i in range(3))
    if record["mode"] == "always":
        _require(all(bit is True for bit in sends), "missing unconditional send")
        _same(proposals, issued, "wrong unconditional input")
        # Validate vectors without imposing a threshold-triggered send at zero delta.
        for q in proposals:
            check_path([q], [q], [True], threshold=0.0)
        region = None
    else:
        region = check_path(proposals, issued, sends, threshold=threshold)
    return region, {"completed": reached, "calls": len(rows), "updates": sum(sends)}


def _split(left, right):
    """The two histories must agree up to the proposal at the first different send."""
    for i, (x, y) in enumerate(zip(left["rows"], right["rows"], strict=False)):
        if x[2] != y[2]:
            _same(x[0], y[0], "proposal already changed before the split")
            _require(x[2] and not y[2] and x[1] != y[1], "invalid first changed command")
            return i
        _same(x, y, "prefix mismatch before first changed command")
    raise ValueError("adjacent paths lack a changed command")


def _cost(rows):
    return {k: sum(r[k] for r in rows) for k in ("reset_ns", "wall_ns", "cpu_ns")} | {
        "episodes": len(rows),
        "calls": sum(len(r["rows"]) for r in rows),
    }


class _Study:
    def __init__(self, files, *, sources=SOURCES):
        self.files = dict(files)
        self.context = _context(self.take("identity.json"), sources=sources)
        self.starts = {}
        self.sequence = {}
        self.resets = {}
        self.records = []

    def take(self, name):
        path = "evidence/" + name
        _require(path in self.files, f"missing evidence {name}")
        return decode_json(self.files.pop(path))

    def phase(self, key):
        start = fields(self.take(f"{key}/started.json"), {"process", "phase"})
        _pin(start["process"], 32)
        _require(
            start["phase"] == key and start["process"] not in self.starts.values(),
            "phase identity mismatch",
        )
        self.starts[key] = start["process"]
        self.sequence[key] = 0

    def episode(self, phase, name, seed, mode, t, *, select=None, measure=_measure):
        root = f"{phase}/{name}"
        assignment = dict(
            process=self.starts[phase],
            order=self.sequence[phase],
            seed=seed,
            mode=mode,
            threshold=t,
            context=self.context,
        )
        self.sequence[phase] += 1
        _same(self.take(root + ".start.json"), assignment, "start differs from assignment")
        r = self.take(root + ".json")
        fields(
            r,
            {*assignment, "reset", "rows", "wall_ns", "cpu_ns", "reset_ns"}
            | ({"region"} if mode == "cover" else set()),
        )
        if select is not None:
            # The rule is assigned before reset. Its choice is determined by
            # the first proposal and is only known after the start receipt.
            _require(t is None, "choice cannot precede the observation")
            assignment["threshold"] = select(r["rows"][0][0][0])
        _same({k: r[k] for k in assignment}, assignment, "wrong trial identity")
        _require(_time(r["reset_ns"]) <= _time(r["wall_ns"]), "reset longer than trial")
        _time(r["cpu_ns"])
        region, metrics = measure(r)
        _require(r["reset"] == self.resets.setdefault(seed, r["reset"]), "changed sampled reset")
        self.records.append(r)
        return r, region, metrics

    def finish(self):
        costs = {}
        for phase, process in self.starts.items():
            record = fields(
                self.take(f"{phase}/completed.json"),
                {"process", "calls", "wall_ns", "cpu_ns", "setup_ns"},
            )
            _require(
                record["process"] == process
                and type(record["calls"]) is int
                and record["calls"] == self.sequence[phase],
                "phase mismatch",
            )
            observed = _cost([r for r in self.records if r["process"] == process])
            _require(
                _time(record["setup_ns"]) + observed["wall_ns"] <= _time(record["wall_ns"])
                and observed["cpu_ns"] <= _time(record["cpu_ns"]),
                "cost inconsistency",
            )
            costs[phase] = record
        _require(not self.files, "unexpected, failed or omitted work in packet")
        return {
            "phases": costs,
            "by_method": {
                k: _cost([r for r in self.records if r["mode"] == k])
                for k in sorted({r["mode"] for r in self.records})
            },
        }


def _cell(cells, t):
    for row in cells:
        if row["first"] <= t <= row["last"]:
            return row
    return None


def _score(metrics, base):
    ok = all(
        a["completed"] and a["calls"] <= b["calls"] and a["updates"] <= b["updates"]
        for a, b in zip(metrics, base, strict=True)
    )
    updates = sum(a["updates"] for a in metrics)
    return {
        "eligible": ok and updates < sum(b["updates"] for b in base),
        "updates": updates,
        "calls": sum(a["calls"] for a in metrics),
        "per_reset": metrics,
    }


def _best(options):
    return min(
        (o for o in options if o["eligible"]),
        key=lambda o: (o["updates"], o["calls"], o["first"]),
        default=None,
    )


def _match(row, expected):
    _same(row["rows"], expected["rows"], "direct observation disagrees with covered path")


def _solve(files, check_selected):
    study = _Study(files)
    study.phase("cover")
    study.phase("challenge")
    base, alternate, paths, per_seed = [], [], [], []
    grid = [[] for _ in GRID]
    complete = True
    for seed in SEEDS:
        entries = []
        t = 0.0
        while t is not None and len(entries) < 192:
            name = f"{seed}-{len(entries)}"
            r, region, m = study.episode("cover", name, seed, "cover", t)
            _same(r["region"], [region.first, region.last], "incorrect region")
            _require(region.first == t, "overlap in threshold coverage")
            split = _split(entries[-1]["trial"], r) if entries else None
            entries.append(
                {"first": t, "last": region.last, "metrics": m, "split": split, "trial": r}
            )
            t = region.next_threshold
        complete &= t is None
        paths.append(entries)
        _, _, baseline = study.episode("challenge", f"{seed}-always", seed, "always", None)
        base.append(baseline)
        other, _, metrics = study.episode("challenge", f"{seed}-alternate", seed, "alternate", None)
        alternate.append(metrics)
        if t is None:
            _match(other, entries[-1]["trial"])
        for j, setting in enumerate(GRID):
            trial, _, metrics = study.episode(
                "challenge", f"{seed}-grid-{j}", seed, "grid", setting
            )
            grid[j].append(metrics)
            covered = _cell(entries, setting)
            if covered:
                _match(trial, covered["trial"])
        for j, entry in enumerate(entries):
            edge, _, _ = study.episode(
                "challenge", f"{seed}-edge-{j}", seed, "endpoint", entry["last"]
            )
            _match(edge, entry["trial"])
        per_seed.append(
            {
                "seed": seed,
                "next_uncovered": t,
                "paths": [{k: v for k, v in e.items() if k != "trial"} for e in entries],
            }
        )
    combined = []
    if complete:
        for first in sorted({e["first"] for group in paths for e in group}):
            cells = [_cell(group, first) for group in paths]
            combined.append(
                {
                    "first": first,
                    "last": min(r["last"] for r in cells),
                    **_score([r["metrics"] for r in cells], base),
                }
            )
    choice = _best(combined)
    if check_selected and choice is not None:
        study.phase("selected")
        for seed, group in zip(SEEDS, paths, strict=True):
            trial, _, _ = study.episode("selected", str(seed), seed, "selected", choice["first"])
            _match(trial, _cell(group, choice["first"])["trial"])
    return {
        "schema": "nisayon.lift_threshold.assessment.v1",
        "context": study.context,
        "coverage": "complete" if complete else "unresolved",
        "resets": per_seed,
        "always": base,
        "alternate": _score(alternate, base),
        "common_regions": len(combined),
        "eligible_regions": sum(r["eligible"] for r in combined),
        "choice": choice,
        "first_grid_choice": _best(
            [{"first": t, **_score(g, base)} for t, g in zip(GRID, grid, strict=True)]
        ),
        "directly_rechecked": check_selected and choice is not None,
        "cost": study.finish(),
        "deployment_decision": "unresolved",
    }


def review(path: Path, *, expected_sha256: str) -> dict:
    """Check external bytes, trials, coverage, choice and observed costs from scratch."""
    _pin(expected_sha256)
    index, files, sha = _read_bundle(Path(path), schema=SCHEMA, identity_field="protocol_sha256")
    _require(sha == expected_sha256 and index["protocol_sha256"] == PROTOCOL, "review pin mismatch")
    stored = decode_json(files.pop("assessment.json"))
    result = _solve(files, True)
    _same(result, stored, "assessment disagrees with retained evidence")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        result = review(args.bundle, expected_sha256=args.sha256)
    except (ValueError, OSError) as err:
        parser.exit(2, f"invalid review: {err}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
