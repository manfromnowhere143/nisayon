"""A session is an optimization. Committed receipts still determine the answer."""

import json
import os
import pickle
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from nisayon.engine import succession as api
from nisayon.engine import succession_review as reader
from nisayon.engine.io import canonical_bytes
from nisayon.qualification.bundle import _read_bundle

ARCHIVE = (
    Path(__file__).resolve().parents[2]
    / "docs/experiments/results/succession-2026-12-13/study/live.nisayon.zip"
)


@pytest.fixture(scope="module")
def records():
    _, files, _ = _read_bundle(ARCHIVE, schema=reader.BUNDLE, identity_field="campaign_sha256")
    return {int(k[-9:-5]): v for k, v in files.items() if k.startswith("evidence/")}


def extend(folder, records, first, stop):
    d = folder / "receipts"
    d.mkdir(exist_ok=True)
    for i in range(first, stop):
        (d / f"{i:04d}.json").write_bytes(records[i])


def test_only_new_events_fold_and_reports_do_not_alias(tmp_path, records, monkeypatch):
    extend(tmp_path, records, 0, 21)
    store = api.CampaignSession(tmp_path)
    expected = api.inspect_campaign(tmp_path)
    consumed = []
    real = reader.Ledger.consume

    def count(self, event):
        consumed.append(event["sequence"])
        return real(self, event)

    monkeypatch.setattr(reader.Ledger, "consume", count)
    snapshot = api.inspect_campaign(store)
    assert consumed == list(range(1, 21))
    snapshot["stages"][0]["trials"][0]["metrics"]["error_m"] = -10
    snapshot["contract"]["baseline"]["kp"] = 1
    snapshot["accepted"].clear()
    assert api.inspect_campaign(store) == expected
    assert consumed == list(range(1, 21))
    extend(tmp_path, records, 21, 26)
    observed = api.inspect_campaign(store, since=expected["checkpoint"])
    assert consumed == list(range(1, 26))
    observed["active"]["trials"].clear()
    assert api.inspect_campaign(store) == api.inspect_campaign(tmp_path)
    with pytest.raises(ValueError, match="changed root requirement"):
        with monkeypatch.context() as m:
            m.setitem(reader.RULE, "ticks", 1)
            api.inspect_campaign(store)


def test_only_the_path_survives_transfer(tmp_path, records, monkeypatch):
    extend(tmp_path, records, 0, 21)
    store = api.CampaignSession(tmp_path)
    expected = api.inspect_campaign(store)
    data = pickle.dumps(store)
    assert len(data) < 1000 and b"trial" not in data
    old = api.replay
    calls = []

    def spy(files):
        calls.append(len(files))
        return old(files)

    monkeypatch.setattr(api, "replay", spy)
    assert api.inspect_campaign(pickle.loads(data)) == expected
    pid = os.getpid()
    with monkeypatch.context() as m:
        m.setattr(api.os, "getpid", lambda: pid + 1)
        assert api.inspect_campaign(store) == expected
    assert calls == [21, 21]


@pytest.mark.parametrize(
    "damage", ["gap", "bad_encoding", "forged_vote", "truncated", "changed_reset"]
)
def test_bad_suffix_cannot_mutate_cached_state(tmp_path, records, damage):
    extend(tmp_path, records, 0, 21)
    s = api.CampaignSession(tmp_path)
    prior = api.inspect_campaign(s)
    extend(tmp_path, records, 21, 41)
    p = tmp_path / "receipts" / "0040.json"
    if damage == "gap":
        (tmp_path / "receipts" / "0024.json").unlink()
    elif damage == "bad_encoding":
        p.write_bytes(b" " + p.read_bytes())
    elif damage == "forged_vote":
        event = json.loads(p.read_bytes())
        event["data"]["advance"] = False
        p.write_bytes(canonical_bytes(event) + b"\n")
    elif damage == "truncated":
        p.write_bytes(p.read_bytes()[:-4])
    else:
        p = tmp_path / "receipts" / "0022.json"
        event = json.loads(p.read_bytes())
        event["data"]["mm_s"] += 1
        p.write_bytes(canonical_bytes(event) + b"\n")
    for path in (s, tmp_path):
        with pytest.raises(ValueError):
            api.inspect_campaign(path)
    extend(tmp_path, records, 21, 41)
    assert api.inspect_campaign(s, since=prior["checkpoint"]) == api.inspect_campaign(tmp_path)


def test_same_tip_and_metadata_cannot_authorize_different_bytes(tmp_path, records):
    extend(tmp_path, records, 0, 41)
    s = api.CampaignSession(tmp_path)
    tip = api.inspect_campaign(s)["checkpoint"]
    p = tmp_path / "receipts" / "0003.json"
    stat = p.stat()
    p.write_bytes(records[3].replace(b'"warnings":0', b'"warnings":1'))
    os.utime(p, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert (p.stat().st_size, p.stat().st_mtime_ns) == (stat.st_size, stat.st_mtime_ns)
    with pytest.raises(ValueError):
        api.inspect_campaign(s, since=tip)
    p.write_bytes(records[3])
    assert api.inspect_campaign(s, since=tip) == api.inspect_campaign(tmp_path)
    for i in range(21, 41):
        (tmp_path / "receipts" / f"{i:04d}.json").unlink()
    with pytest.raises(ValueError, match="ancestry"):
        api.inspect_campaign(s, since=tip)
    assert api.inspect_campaign(s) == api.inspect_campaign(tmp_path)


def test_session_export_uses_full_verifier(tmp_path, records, monkeypatch):
    root = tmp_path / "store"
    root.mkdir()
    extend(root, records, 0, 21)
    store = api.CampaignSession(root)
    report = api.inspect_campaign(store)
    seen = []
    original = reader.Ledger.consume

    def count(self, event):
        seen.append(event["sequence"])
        return original(self, event)

    monkeypatch.setattr(reader.Ledger, "consume", count)
    api.export_campaign(
        store, tmp_path / "test.nisayon.zip", expected_checkpoint=report["checkpoint"]
    )
    assert seen == list(range(1, 21)) * 2


@pytest.mark.parametrize("edge", ["during", "before", "after"])
def test_killed_writer_with_a_warm_reader(tmp_path, edge):
    if os.getenv("NISAYON_REQUIRE_NATIVE"):
        __import__("mujoco")
    else:
        pytest.importorskip("mujoco")
    base = {"kp": 120, "kd": 10, "hold_ms": 1}
    change = {**base, "kp": 140}
    path = tmp_path / "store"
    s = api.CampaignSession(path)

    def enroll(report, c):
        return api.enroll(
            s, c, expected_parent=report["head"], expected_checkpoint=report["checkpoint"]
        )

    initial = api.create_campaign(s, base, panels=[[0], [20], [40]], known_mm_s=[-100, 50, 200])
    old = api.resume(s, enroll(initial, base))
    key = enroll(old, change)
    partial = api.resume(s, key, max_trials=5)
    assert api.inspect_campaign(s) == partial
    worker = """
import json,os,signal,sys
from pathlib import Path
from nisayon.engine import succession as api
s=api.CampaignSession(sys.argv[1])
api.inspect_campaign(s)
edge=sys.argv[3]
link=os.link
def die():
    os.kill(os.getpid(),signal.SIGKILL)
def intercept(src,dst,**kw):
    entry=json.loads(Path(src).read_bytes())
    promote=entry.get('kind')=='decision' and entry['data']['advance']
    if promote and edge=='before':die()
    link(src,dst,**kw)
    if promote and edge=='after':die()
os.link=intercept
if edge=='during':
    api.slider_native.execute=lambda *a:die()
api.resume(s,sys.argv[2])
raise AssertionError('failed to interrupt')
"""
    p = subprocess.run([sys.executable, "-c", worker, str(s), key, edge], timeout=60, check=False)
    assert p.returncode == -signal.SIGKILL
    state = api.inspect_campaign(s, since=partial["checkpoint"])
    assert state == api.inspect_campaign(path)
    assert (state["head"] != old["head"]) == (edge == "after")
    final = api.resume(s, key, since=state["checkpoint"])
    assert final == api.resume(s, key) == api.inspect_campaign(path)
    latest = final["stages"][-1]
    assert latest["status"] == "supported" and final["accepted"] == change
    assert len(latest["attempts"]) == 6 + (edge == "during")
    assert latest["trials"][:5] == partial["active"]["trials"]
    if edge == "during":
        assert latest["attempts"][-2]["status"] == "interrupted"
        assert latest["attempts"][-1]["execution"] == "repeat_after_loss"
