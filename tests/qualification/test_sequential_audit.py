"""Finite-frame decisions against a second calculation and real SDK receipts."""

from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import sys
from copy import deepcopy
from itertools import product
from pathlib import Path
from types import SimpleNamespace

import pytest

from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

HERE = Path(__file__).resolve().parents[2] / "examples/qualification/sequential_audit"


@pytest.fixture(scope="module")
def audit():
    names = ("contract", "verify", "fixture", "provider", "run", "enumerate_risks", "recheck")
    with pytest.MonkeyPatch.context() as mp:
        mp.syspath_prepend(str(HERE))
        old = {key: sys.modules.pop(key) for key in names if key in sys.modules}
        try:
            yield SimpleNamespace(**{key: importlib.import_module(key) for key in names})
        finally:
            for key in names:
                sys.modules.pop(key, None)
            sys.modules.update(old)


def spec(audit, size=8, limit=2, method="sequential", errors=0, cap=None):
    frame, bindings = audit.fixture.design(["demo", "AB", 0, 26, "clean"])
    return {
        "frame": frame[:size],
        "bindings": bindings,
        "cap": size if cap is None else cap,
        "rule": {
            "method": method,
            "maximum_failures": limit,
            "max_errors": errors,
            "error_basis_sha256": digest("assumption") if errors is not None else None,
        },
    }


def rows(plan, outcomes):
    pin = digest(plan)
    return [
        {
            "episode_id": plan["audit"]["selected"][i]["episode_id"],
            "outcome": outcome,
            "plan_sha256": pin,
            "reference_sha256": None
            if outcome in ("invalid", "unmeasured")
            else digest([i, outcome]),
        }
        for i, outcome in enumerate(outcomes)
    ]


def compare(audit, plan, outcomes):
    pin = digest(plan)
    labels = rows(plan, outcomes)
    result = audit.provider.assess(plan, labels, expected_sha256=pin)
    assert audit.verify.recompute(plan, labels, pin) == result
    assert result["deployment_decision"] == "unresolved"
    assert result["automatic_acceptance"] is False
    return result


def test_terminal_decisions_are_not_interchangeable(audit):
    for method in ("fixed", "curtailed", "sequential"):
        plan = audit.provider.freeze(spec(audit, method=method))
        five = ["success"] * 5
        early = compare(audit, plan, five)
        if method == "sequential":
            assert early["verdict"] == "supported"
            with pytest.raises(ValueError, match="stopping"):
                compare(audit, plan, five + ["failure"])
        else:
            assert early["next_episode_id"] == plan["audit"]["selected"][5]["episode_id"]
            assert compare(audit, plan, five + ["failure"] * 3)["verdict"] == "rejected"


@pytest.mark.parametrize("method", ["fixed", "curtailed", "sequential"])
def test_no_rounding_of_equality_or_empty_budget(audit, method):
    plan = audit.provider.freeze(spec(audit, size=40, limit=1, cap=1, method=method))
    # One failure in one draw has probability exactly 1/40 at K=1.
    if method == "curtailed":
        assert compare(audit, plan, [])["reason"] == "irreducible_uncertainty"
    else:
        assert compare(audit, plan, ["failure"])["verdict"] == "unresolved"
    costly = audit.provider.freeze(spec(audit, size=40, limit=8, method=method, cap=24))
    assert (
        compare(
            audit, costly, ["success"] * {"fixed": 24, "curtailed": 22, "sequential": 13}[method]
        )["verdict"]
        == "supported"
    )


def test_thresholds_every_limit_and_cap(audit):
    for n in range(1, 17):
        for limit, cap, method in product(range(n), range(1, n + 1), audit.contract.METHODS):
            key = n, limit, cap, method
            assert audit.provider.boundaries(*key) == audit.verify.reference_table(*key)
    for n, limit in ((256, 0), (256, 127), (256, 255)):
        assert audit.provider.boundaries(n, limit, n, "sequential") == audit.verify.reference_table(
            n, limit, n, "sequential"
        )


def test_all_paths_and_wrong_binary_labels(audit):
    enum = audit.enumerate_risks
    comparisons, witness = enum.small_paths()
    assert comparisons == 509934
    assert witness["path"] == [0] * 5 + [1] * 3
    assert witness["conditional_paths"] == 56
    assert enum.corrupted_paths()["views"] == 327680
    for cap in (24, 40):
        fixed, curtailed, seq = (enum.counts(40, cap, 8, m) for m in audit.contract.METHODS)
        assert all(c["different_from_fixed"] == 0 for c in curtailed)
        assert all(
            c["reviewed_sum"] <= f["reviewed_sum"] for c, f in zip(curtailed, fixed, strict=True)
        )
        assert seq[8]["false_reject"] > 0 and seq[9]["false_support"] > 0


@pytest.mark.parametrize("method", ["fixed", "curtailed", "sequential"])
def test_unknowns_and_invalid_stops(audit, method):
    unknown = audit.provider.freeze(spec(audit, method=method, errors=None))
    assert compare(audit, unknown, [])["reason"] == "unqualified_reference"
    with pytest.raises(ValueError):
        compare(audit, unknown, ["success"])
    plan = audit.provider.freeze(spec(audit, method=method, errors=1))
    assert compare(audit, plan, ["invalid"])["reason"] == "invalid_reference"
    with pytest.raises(ValueError):
        compare(audit, plan, ["invalid", "failure"])
    outcomes = ["failure", "unclear", "unmeasured", "success"] * 2
    for end in range(1, 9):
        result = compare(audit, plan, outcomes[:end])
        if result["next_episode_id"] is None:
            break
    assert result["verdict"] == "unresolved"
    assert compare(audit, plan, ["failure"] * 2)["witness"]["possible_prefix_failures"] == [1, 2]


def test_curtailment_preserves_even_unresolved_completions(audit):
    plan = audit.provider.freeze(spec(audit, size=4, limit=1, method="curtailed", errors=1))
    for labels in product(("success", "failure", "unclear"), repeat=4):
        for t in range(5):
            outcome = compare(audit, plan, labels[:t])
            if outcome["next_episode_id"] is None:
                break
        if labels.count("success") == 4:
            expected = "supported"
        elif labels.count("failure") >= 3:
            expected = "rejected"
        else:
            expected = "unresolved"
        assert outcome["verdict"] == expected


@pytest.mark.parametrize(
    "field,value",
    [
        ("max_errors", True),
        ("max_errors", -1),
        ("max_errors", 9),
        ("error_basis_sha256", None),
        ("maximum_failures", 8),
        ("maximum_failures", 1.5),
        ("method", "adapt_after_seeing_labels"),
    ],
)
def test_rule_shape_before_any_draw(audit, monkeypatch, field, value):
    value_spec = spec(audit)
    value_spec["rule"][field] = value
    monkeypatch.setattr(
        audit.provider,
        "freeze_monitoring_audit",
        lambda *a, **kw: pytest.fail("drew before validation"),
    )
    with pytest.raises(ValueError):
        audit.provider.freeze(value_spec)


@pytest.mark.parametrize(
    "damage",
    [
        "skip",
        "duplicate",
        "grade",
        "missing_reference",
        "cross_plan",
        "scope",
        "session",
        "draw",
        "implementation",
        "budget",
    ],
)
def test_no_stale_or_reordered_prefix(audit, damage):
    plan = audit.provider.freeze(spec(audit))
    pin = digest(plan)
    labels = rows(plan, ["failure", "success"])
    if damage == "skip":
        labels.reverse()
    elif damage == "duplicate":
        labels[1] = labels[0]
    elif damage == "grade":
        labels[0]["outcome"] = 0.75
    elif damage == "missing_reference":
        labels[1]["reference_sha256"] = None
    elif damage == "cross_plan":
        labels[0]["plan_sha256"] = "0" * 64
    elif damage == "scope":
        plan["audit"]["bindings"]["policy_sha256"] = digest("changed")
    elif damage == "session":
        plan["audit"]["frame"][0]["session_id"] = "another"
    elif damage == "draw":
        plan["audit"]["draws"]["accepted"][0] = True
    elif damage == "implementation":
        plan["implementation_sha256"] = "0" * 64
    else:
        plan["rule"]["maximum_failures"] += 1
    with pytest.raises(ValueError):
        audit.provider.assess(plan, labels, expected_sha256=pin)
    with pytest.raises(ValueError):
        audit.verify.recompute(plan, labels, pin)


def test_interrupted_acquisition_preserves_intent_and_returned_prefix(audit, monkeypatch, tmp_path):
    plan = audit.provider.freeze(spec(audit))
    first = plan["audit"]["selected"][0]["episode_id"]
    original = audit.run.label_one

    def interrupted(runtime, reference, key, pin):
        if key != first:
            raise KeyboardInterrupt
        return original(runtime, reference, key, pin)

    monkeypatch.setattr(audit.run, "label_one", interrupted)
    with pytest.raises(KeyboardInterrupt):
        audit.run.acquire(plan, {"config": "AB", "r": 0}, "clean", native=False, journal=tmp_path)
    saved = audit.contract.read(tmp_path / "000/label.json")
    assert saved["episode_id"] == first
    next_id = audit.verify.recompute(plan, [saved], digest(plan))["next_episode_id"]
    assert audit.contract.read(tmp_path / "001/request.json")["episode_id"] == next_id
    assert not (tmp_path / "001/label.json").exists()


def invoke(path, *args, expected=0):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    result = subprocess.run(
        [sys.executable, str(path), *map(str, args)], text=True, capture_output=True, env=env
    )
    assert result.returncode == expected, (result.stdout, result.stderr)
    return json.loads(result.stderr if expected == 2 else result.stdout)


def test_cli_resume_and_reader_without_producer(audit, tmp_path):
    p = HERE / "provider.py"
    write_json(tmp_path / "spec.json", spec(audit))
    plan_path = tmp_path / "plan.json"
    pin = invoke(p, "freeze", tmp_path / "spec.json", "--out", plan_path)["plan_sha256"]
    plan = audit.contract.read(plan_path)
    assert pin == digest(plan)
    invoke(p, "freeze", tmp_path / "spec.json", "--out", plan_path, expected=2)
    cmd = ["assess", plan_path, "--plan-sha256", pin, "--labels"]
    labels = rows(plan, ["success"] * 5)
    write_json(tmp_path / "one", labels[:1])
    write_json(tmp_path / "five", labels)
    before = tmp_path / "before"
    record = tmp_path / "final"
    first = invoke(p, *cmd, tmp_path / "one", "--out", before, expected=3)
    prior = ["--previous", before, "--previous-sha256", first["record_file_sha256"]]
    revised = deepcopy(labels)
    revised[0]["reference_sha256"] = "0" * 64
    write_json(tmp_path / "revised", revised)
    invoke(p, *cmd, tmp_path / "revised", *prior, "--out", record, expected=2)
    invoke(p, *cmd, tmp_path / "five", *prior[:-1], "a" * 64, "--out", record, expected=2)
    last = invoke(p, *cmd, tmp_path / "five", *prior, "--out", record)
    for name in ("contract.py", "verify.py"):
        shutil.copyfile(HERE / name, tmp_path / name)
    checked = invoke(
        tmp_path / "verify.py", record, "--plan-sha256", pin, "--sha256", last["record_file_sha256"]
    )
    assert checked["review"] == "matched"
    assert checked["assessment"]["verdict"] == "supported"
    tampered = audit.contract.read(record)
    tampered["assessment"]["verdict"] = "rejected"
    record.write_bytes(canonical_bytes(tampered))
    invoke(
        tmp_path / "verify.py",
        record,
        "--plan-sha256",
        pin,
        "--sha256",
        file_digest(record),
        expected=2,
    )
    for data in ('{"x":1,"x":2}', '{"x":1e-999}', '{"x":NaN}'):
        record.write_text(data)
        invoke(p, "freeze", record, "--out", tmp_path / "bad", expected=2)


@pytest.fixture(scope="module")
def matrix(audit, tmp_path_factory):
    out = tmp_path_factory.mktemp("assigned-audit") / "run"
    pin = audit.run.run(out)
    return out, pin


def test_real_bundles_confirmation_and_both_implementations(audit, matrix, monkeypatch):
    root, pin = matrix

    def forbidden(*args, **kwargs):
        pytest.fail("review must not call fixture producer")

    for module, func in (
        (audit.run, "label_one"),
        (audit.run, "sentinel"),
        (audit.provider, "assess"),
        (audit.provider, "boundaries"),
    ):
        monkeypatch.setattr(module, func, forbidden)
    report = audit.recheck.check(root, pin)
    assert len(report["rows"]) == 80
    for arm, totals in report["per_arm"].items():
        assert [totals[k] for k in audit.recheck.VERDICTS] == [6, 4, 6]
        assert totals["false_reject"] == totals["false_support"] == 0
        assert totals["confirmation_checks"] == 16 and totals["missing_sentinels"] == 1
        assert totals["complete_cost"] is None
        assert (
            totals["label_calls"]
            == {
                "full": 561,
                "dependency": 320,
                "sdk_fixed": 401,
                "sdk_sequential": 247,
                "native_sequential": 247,
            }[arm]
        )
    cases = {r["case"]: r for r in report["rows"] if r["arm"] == "sdk_sequential"}
    assert cases["combined"]["decision"] == "rejected"
    assert cases["speed"]["decision"] == cases["exposure"]["decision"] == "supported"
    assert cases["scorer_only"]["reused"] and cases["unrelated"]["reused"]
    assert cases["scorer_only"]["decision"] == "rejected"
    assert cases["missing_confirmation"]["decision"] == "unresolved"
    assert cases["shared_error"]["decision"] == "unresolved"
    with pytest.raises(FileExistsError):
        audit.run.run(root)


@pytest.mark.parametrize(
    "damage", ["receipt", "omit", "source", "stale", "sentinel", "relabel", "claim"]
)
def test_renewing_index_digest_does_not_repair_changed_evidence(audit, matrix, tmp_path, damage):
    root, pin = matrix
    # Overlay the first few inputs without writing through to the original packet.
    for directory in ("records", "bundles", "conditions"):
        (tmp_path / directory).symlink_to(root / directory, target_is_directory=True)
    index = audit.contract.read(root / "index.json", pin=pin)
    freeze = audit.contract.read(root / "freeze.json")
    first = index["rows"][0]
    if damage == "receipt":
        index["rows"][2]["bundle_sha256"] = "0" * 64
    elif damage == "omit":
        index["rows"].pop()
    elif damage == "source":
        freeze["source_sha256"]["provider.py"] = "0" * 64
    elif damage == "stale":
        first["actions"]["observe"] = "reuse"
    elif damage == "sentinel":
        first["actions"]["confirm"] = "reuse"
    elif damage == "relabel":
        first["confirm"]["travel_um"] += 1
    else:
        first["review"]["deployment_decision"] = "accepted"
    write_json(tmp_path / "freeze.json", freeze)
    index["freeze_sha256"] = file_digest(tmp_path / "freeze.json")
    write_json(tmp_path / "index.json", index)
    with pytest.raises(ValueError):
        audit.recheck.check(tmp_path, file_digest(tmp_path / "index.json"))


def test_motion_interaction_is_stateless_and_cache_rejects_mutation(audit, tmp_path):
    run = audit.run
    assert run.travel("AB", 40) == run.travel("BA", 40) == 1600
    fixture = audit.fixture
    orders = audit.contract.read(HERE / "orders.json", pin=fixture.ORDERS)
    prior = fixture.assignment(
        fixture.study()["cases"][4], "curtailed", orders, audit.provider.LOADED_ID
    )
    changed = fixture.assignment(
        fixture.study()["cases"][5], "curtailed", orders, audit.provider.LOADED_ID
    )
    assert prior["display"] != changed["display"] and prior["population"] == changed["population"]
    _, _, saved = run.native(prior, None, False, {}, tmp_path / "first")
    saved["results"][0][0]["outcome"] = "failure"
    data, actions, _ = run.native(changed, saved, False, {}, tmp_path / "second")
    assert actions["observe"] == "run" and data["observe"][0]["outcome"] == "success"
