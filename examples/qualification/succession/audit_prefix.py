"""Compare every committed boundary of the interrupted study with full replay."""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path

from reference import check
from review import DEFAULT, PIN, read

from nisayon.engine import succession as campaign
from nisayon.engine.io import canonical_bytes, digest, file_digest
from nisayon.engine.succession_review import BUNDLE
from nisayon.qualification.bundle import _read_bundle


def outcome(store, **kw):
    try:
        return campaign.inspect_campaign(store, **kw)
    except ValueError as exc:
        return type(exc).__name__


def compare(folder):
    index = read(DEFAULT / "index.json", PIN)
    live = read(DEFAULT / "live.json", index["arms"]["live"])
    archive = DEFAULT / "live.nisayon.zip"
    check(file_digest(archive) == live["bundle_sha256"], "wrong archive")
    _, raw, _ = _read_bundle(archive, schema=BUNDLE, identity_field="campaign_sha256")
    files = {k.removeprefix("evidence/"): v for k, v in raw.items() if k.startswith("evidence/")}
    records = folder / "receipts"
    records.mkdir()
    session = campaign.CampaignSession(folder)
    rows = []
    for i, name in enumerate(sorted(files)):
        (records / name).write_bytes(files[name])
        reports = {}
        order = ("full", "session") if i % 2 == 0 else ("session", "full")
        times = {}
        for mode in order:
            start = time.perf_counter_ns()
            report = campaign.inspect_campaign(folder if mode == "full" else session)
            times[mode] = time.perf_counter_ns() - start
            reports[mode] = canonical_bytes(report)
        check(reports["full"] == reports["session"], f"disagreement at {i}")
        rows.append({"last": i, "tip": report["checkpoint"], "report": digest(report), "ns": times})
    check(len(rows) == 143 and rows[-1]["tip"] == live["checkpoint"], "incomplete")
    check(reports["full"] + b"\n" == raw["assessment.json"], "archive report")

    # An index over file names, timestamps, sizes and tip would declare a hit.
    def cheap_key():
        return [
            (p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(records.iterdir())
        ], file_digest(records / "0142.json")

    before = cheap_key()
    target = records / "0003.json"
    original = target.read_bytes()
    stat = target.stat()
    bad = original.replace(b'"warnings":0', b'"warnings":1', 1)
    check(len(bad) == len(original) and original != bad, "need same-size alteration")
    target.write_bytes(bad)
    os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    check(cheap_key() == before, "metadata control ineffective")
    check(outcome(session) == outcome(folder) == "ValueError", "stale prefix")
    target.write_bytes(original)
    check(digest(campaign.inspect_campaign(session)) == rows[-1]["report"], "restoration")

    # An older valid history can only be challenged against a pin retained elsewhere.
    for name in sorted(files)[81:]:
        (records / name).unlink()
    earlier = campaign.inspect_campaign(session)
    check(digest(earlier) == rows[80]["report"], "valid older prefix")
    check(
        outcome(session, since=rows[-1]["tip"])
        == outcome(folder, since=rows[-1]["tip"])
        == "ValueError",
        "rollback",
    )
    return {
        "input": live["bundle_sha256"],
        "prefixes": rows,
        "same_metadata_and_tip": True,
        "alteration_refused": True,
        "restored": True,
        "older_history_readable_without_pin": True,
        "rollback_refused_with_pin": True,
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(compare(Path(tmp)), indent=2))
