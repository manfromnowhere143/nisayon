"""Development registration, rate evidence and retained failure witnesses."""

import json
import math
import shutil

import pytest

from nisayon.engine.identity import _python_sources
from nisayon.engine.io import digest
from nisayon.verification.__main__ import ROOT, compare, record
from nisayon.verification.frame import evaluate, forced, read
from nisayon.verification.rate import certificate, run, verify
from nisayon.verification.residual import K, N, interval, rectify


def trial(n=300):
    p = dict(loss_pp=5, configuration="d" * 64, blocks=list(map(str, range(n))))
    data = [
        dict(block=k, configuration=p["configuration"], candidate=[1] * 4, reference=[1] * 4)
        for k in p["blocks"]
    ]
    return p, data


def test_exact_stops_and_provenance():
    p, rows = trial()
    answer = run(p, rows, replay=True)
    assert answer["verdict"] == "accept" and answer["blocks"] == 111
    assert run(p, rows)["flags"] == ["unplanned_continuation"]
    prefix = rows[:111]
    pins = dict(expected_plan_sha256=digest(p), expected_rows_sha256=digest(prefix))
    c = certificate(p, prefix, **pins)
    assert c["deployment"] == "unresolved"
    assert verify(c, p, prefix, **pins)
    with pytest.raises(ValueError, match="reproduce"):
        verify(c | {"verdict": "reject"}, p, prefix, **pins)
    with pytest.raises(ValueError, match="trusted pins"):
        certificate(p, prefix[:-1], **pins)
    assert run(p, prefix[:-1])["flags"] == ["truncated_unresolved"]
    p, rows = trial(32)
    rows[-1]["candidate"][0] = 0
    assert run(p, rows)["verdict"] == "unresolved"
    p, rows = trial()
    for row in rows:
        row["candidate"] = [0] * 4
    assert run(p, rows, replay=True)["blocks"] == 7
    assert run(p, rows[:7])["verdict"] == "reject"


@pytest.mark.parametrize(
    "key,value,reason",
    [
        ("configuration", "a" * 64, "configuration_drift"),
        ("block", "0", "block_reused_or_out_of_order"),
        ("candidate", [True] * 4, "invalid_outcome"),
        ("reference", [0, 0, 1], "invalid_outcome"),
    ],
)
def test_veto(key, value, reason):
    plan, rows = trial()
    rows[1][key] = value
    answer = run(plan, rows, replay=True)
    assert answer["flags"] == [reason] and answer["verdict"] == "unresolved"


@pytest.mark.parametrize("span,flag", [(27, "split_drift"), (8, "serial_dependence")])
def test_vary_discordance(span, flag):
    plan, rows = trial()
    for row in rows[:span]:
        row["reference"][1] = 0
    result = run(plan, rows, replay=True)
    assert result["blocks"] == 64 and result["verdict"] == "unresolved"
    assert result["flags"] == [flag + ":early"]


def test_every_residual_total_has_exact_finite_coverage():
    assert interval(0) == (0, 4) and interval(0, 20) == (0, 2)
    for total in range(N + 1):
        miss = sum(
            math.comb(total, x) * math.comb(N - total, K - x)
            for x in range(K + 1)
            if not interval(x)[0] <= total <= interval(x)[1]
        )
        assert 160 * miss <= math.comb(N, K)
    with pytest.raises(ValueError):
        rectify([0] * N, [1] * (K - 1))
    assert rectify([1] * N, [0] * K)["upper"] <= 4
    assert forced([[0] * 4] * 120, [108, 0, 0, 0]) == ("reject", 32)


def test_development_failures_are_visible():
    table = evaluate(ROOT)
    compare(ROOT / "frame.json", table, False)
    oc = json.loads((ROOT / "operating.json").read_bytes())
    cert = record(ROOT, table, oc)
    compare(ROOT / "certificate.json", cert, False)
    assert cert["decision"] == "WITHDRAWN" and cert["reserved"] == "closed"
    arms = table["overall"]["arms"]
    assert arms["A3"] == arms["A1"] and arms["A3"]["unsafe"] == 8
    assert arms["forced"]["correct"] == arms["A0"]["correct"] == 102
    assert arms["A4"]["unresolved"] == 78
    assert arms["A4-panel"]["totals"]["fresh"] > arms["forced"]["totals"]["fresh"]
    example = next(r for r in table["cases"] if r["case"] == "normalization-1")
    assert example["candidate"][1] == 101 and example["required"][1] == 102
    assert example["declarations"]["capture"]["arms"]["A5"]["decision"] == "accept"
    assert example["truth"] == "reject"
    assert all(r["declarations"][r["actual"]]["arms"]["A3"]["correct"] for r in table["cases"])
    assert max(x["miss"] for x in table["coverage"]) <= 5000
    paths = {r["name"]: r for r in oc["scenarios"]}
    assert paths["good-5pp-q6"]["accept"] == 53219
    assert paths["misuse-four-copies-per-block"]["accept"] == 24184
    assert all(r["paths"] >= 100000 and r["g1"] is not False for r in paths.values())


def test_archive_must_match(tmp_path):
    for name in (
        "registration.json",
        "dev-seeds.json",
        "pilot/receipt.json",
        "pilot/rows.jsonl.gz",
    ):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    with (tmp_path / "pilot/rows.jsonl.gz").open("ab") as f:
        f.write(b"damage")
    with pytest.raises(ValueError, match="archive mismatch"):
        read(tmp_path, "pilot")


def test_installed_identity_checks_every_module(tmp_path):
    source = tmp_path / "__init__.py"
    source.write_text("pass")
    old = _python_sources(tmp_path)
    (tmp_path / "nested").mkdir()
    child = tmp_path / "nested/module.py"
    child.write_text("pass")
    assert old != _python_sources(tmp_path)
    (tmp_path / "alias.py").symlink_to(child)
    with pytest.raises(ValueError, match="linked"):
        _python_sources(tmp_path)
