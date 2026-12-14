"""Check the assigned panels, decision semantics and exact quota from primitive observations."""

import itertools
from fractions import Fraction
from pathlib import Path

import pytest

from examples.qualification.lift_threshold import locked, panels, run
from nisayon import __version__
from nisayon.engine import lift_budget as lb
from nisayon.engine import lift_panels as lp
from nisayon.engine.io import canonical_bytes, decode_json, file_digest

ROOT = panels.HERE
LOCK = "338f0300b8ad72f50bf8c14f6bda66bae266cf88605420fde0db9ad82aebaba9"
A = "2dad5fbda42f008f2be0a55df031bb1c4dad015a9449b42918d770d738afef09"


def test_current_writer_cannot_impersonate_the_sealed_runtime():
    with pytest.raises(ValueError, match="differ from lock"):
        locked.verify(LOCK)


@pytest.fixture
def original_layout(tmp_path_factory, monkeypatch):
    """Exercise the real historical lock without changing the current producer."""
    before = locked.ROOT
    root = tmp_path_factory.mktemp("sender-rc4").resolve()
    lock = locked.B / "lock.json"
    assert file_digest(lock) == LOCK
    manifest = decode_json(lock.read_bytes())
    for name in [*manifest, lock.relative_to(before)]:
        data = (before / name).read_bytes()
        if name == "uv.lock":
            data = data.replace(
                f'name = "nisayon-workspace"\nversion = "{__version__}"'.encode(),
                b'name = "nisayon-workspace"\nversion = "0.3.0rc4"',
            )
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    for module in (locked, panels):
        monkeypatch.setattr(module, "ROOT", root)
        monkeypatch.setattr(module, "HERE", root / module.HERE.relative_to(before))
        monkeypatch.setattr(
            module, "__file__", str(root / Path(module.__file__).relative_to(before))
        )
    monkeypatch.setattr(locked, "B", locked.HERE / "B")
    assert locked._manifest() == manifest


def test_distinct_seeds_and_sealed_rule(original_layout):
    frozen, rule = locked.verify(LOCK)
    assert lp.seeds("A") != lp.seeds("B")
    assert len(set(lp.seeds("A") + lp.seeds("B") + list(range(220000, 220032)))) == 96
    assert file_digest(locked.B / "budget.json") == lb.QUOTA_PLAN
    assert file_digest(panels.enrollment("B")) == lb.B_PLAN == frozen["primary_sha256"]
    assert rule == lb._rule(decode_json((locked.B / "rule.json").read_bytes())["selector"])


def test_lock_mandatory_before_trial_and_bytes_protected(monkeypatch, tmp_path, original_layout):
    with pytest.raises(ValueError, match="externally retained"):
        panels.execute("B", tmp_path, None, False)
    assert not list(tmp_path.iterdir())
    expected = locked._manifest()
    for name in ["rule.json", "seeds.json", "budget.json", "frozen-suite.json"]:
        key = str((locked.B / name).relative_to(locked.ROOT))
        assert key in expected
        monkeypatch.setattr(locked, "_manifest", lambda k=key: {**expected, k: "0" * 64})
        with pytest.raises(ValueError, match="differ from lock"):
            locked.verify(LOCK)


def test_quiescent_declaration_collects_only_an_empty_lock(tmp_path):
    d = tmp_path / "declaration"
    (d / "attempts").mkdir(parents=True)
    (tmp_path / "transfer").mkdir()
    lock = d / ".writer.lock"
    lock.touch()
    (d / "attempts/intent.json").write_bytes(b"intent")
    (tmp_path / "transfer/started.json").write_bytes(b"start")
    assert run.inputs(tmp_path) == {
        "evidence/declaration/attempts/intent.json": b"intent",
        "evidence/transfer/started.json": b"start",
    }
    assert lock.exists()
    lock.write_bytes(b"missed evidence")
    with pytest.raises(ValueError, match="lock"):
        run.inputs(tmp_path)
    lock.unlink()
    lock.symlink_to(Path(__file__))
    with pytest.raises(ValueError, match="link"):
        run.inputs(tmp_path)


@pytest.mark.parametrize("mode", lb.ORDER[:-1])
def test_every_binary_four_call_block(mode):
    omit = int(mode[-1]) if mode in lb.PERIODIC else None
    d = None if omit else lp.MENU[lp.FIXED.index(mode)]
    for values in itertools.product((0.0, 1.0), repeat=4):
        gate = locked.Quota(d, omit)
        rows = []
        for n, v in enumerate(values * 2, 1):
            q = [v] * 7
            bit, issued = gate.step(q)
            rows.append([q, issued, bit, 0.85 if n == 8 else 0.81, n * 0.05, "0" * 64])
        r = dict(rows=rows, threshold=d, mode=mode, reset="1" * 64)
        assert lb._quota(r)[1] == dict(completed=True, calls=8, updates=6)
        for i in (0, 4):
            assert rows[i][2] and sum(t[2] for t in rows[i : i + 4]) == 3
            if omit:
                assert rows[i + omit - 1][2] is False
        rows[1][2] = not rows[1][2]
        with pytest.raises(ValueError, match="send"):
            lb._quota(r)


def test_quota_tie_incomplete_lift_and_wrong_hold():
    d = lp.MENU[1]
    gate = locked.Quota(d)
    rows = []
    for n, v in enumerate((0.0, d), 1):
        bit, out = gate.step([v] * 7)
        rows.append([[v] * 7, out, bit, 0.8, n * 0.05, "0" * 64])
    assert not bit and out == [0.0] * 7
    row = dict(mode="intermediate", threshold=d, rows=rows, reset="1" * 64)
    with pytest.raises(ValueError, match="incomplete"):
        lb._quota(row)
    rows[-1][3] = 0.9
    assert lb._quota(row)[1]["updates"] == 1
    rows[-1][1] = [d] * 7
    with pytest.raises(ValueError, match="input"):
        lb._quota(row)


def test_violations_count_once_and_copy_errors_are_distinct():
    good = dict(completed=True, calls=7, updates=5)
    late = dict(completed=True, calls=9, updates=9)
    miss = dict(completed=False, calls=60, updates=10)
    reference = [dict(completed=True, calls=8, updates=8)] * 3
    metrics = {k: [miss, late, late] for k in lp.FIXED}
    metrics["zero"] = [miss, good, good]
    summary = lb._compare(metrics, reference, [1, 2, 3])["maximum"]
    assert summary["violations"] == [1, 2, 3] and summary["net_saving"] == -4
    rule = lp.Rule((Fraction(0),), (0, 4), (True,))
    explained = lb._explain(
        rule, metrics, reference, [1, 2, 3], [Fraction(-1), Fraction(1), -lp.ERROR]
    )
    assert explained == dict(
        no_menu_choice=[1],
        exact_selection_failure=[2],
        additional_at_bounded_error=[3],
        signed_saving_range=[-4, 0],
    )


def test_changed_fit_cannot_borrow_development_evidence():
    data, _ = lp.load(ROOT / "A.nisayon.zip", A)
    f = decode_json(data["evidence/frozen.json"])
    f["arms"]["published"]["indices"][0] = 4
    data["evidence/frozen.json"] = canonical_bytes(f)
    with pytest.raises(ValueError, match="changed training"):
        lp.assess(data, "A", lp.PRIOR, {"published": lp.PUBLISHED})


def test_witness_requires_disjoint_nearest_conflicts():
    good = dict(completed=True, calls=5, updates=4)
    late = dict(completed=True, calls=6, updates=4)
    arms = {k: [late, good, late, good] for k in lp.FIXED}
    arms["maximum"] = [good, late, good, late]
    args = arms, [good] * 4, [11, 12, 13, 14]
    f = [
        dict(radius="0", violations=0),
        dict(radius="1", violations=1),
        dict(radius="2", violations=2),
    ]
    pair = lb._witnesses(*args, list(map(Fraction, [0, 2, 10, 14])), f)
    assert [r["shared_reading"] for r in pair] == ["1", "12"]
    with pytest.raises(ValueError, match="overlapping"):
        lb._witnesses(*args, list(map(Fraction, [0, 2, 4, 14])), f)
    with pytest.raises(ValueError, match="minimum failure count"):
        lb._witnesses(*args, list(map(Fraction, [0, 2, 10, 14])), f[:-1])


def test_retained_three_packet_decisions():
    result = lb.review(
        ROOT, expected_sha256="5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e"
    )
    assert len(result["assigned"]) == 32
    assert result["deployment_decision"] == "unresolved"
    robust = result["original"]["robust"]
    assert not robust["met_rule"]
    assert robust["violations"] == robust["failed"] == [889020946]
    assert robust["gained"] == [3559005783] and not robust["lost"]
    assert robust["net_saving"] == 67 and robust["signed_saving_range"] == [16, 126]
    assert len(robust["additional_at_bounded_error"]) == 3
    assert [v["radius"] for v in result["conflicts"]] == ["20387/8388608", "2030753/67108864"]
    assert result["quota_cost"]["phases"]["transfer"]["calls"] == 288
    assert not result["advantage_at_quota"]
    assert [len(result["quota"][k]["violations"]) for k in ("grid", "omit2", "robust")] == [
        10,
        12,
        15,
    ]


def test_wrong_external_pin_and_wrong_trial_identity():
    with pytest.raises(ValueError, match="wrong budget archive"):
        lb.review(ROOT, expected_sha256="0" * 64)
    data, _ = lp.load(
        ROOT / "B.nisayon.zip", "ba85fdcc504ab7ff1e9325cc78e104d1ee9808a85874c6a82055057139e723be"
    )
    name = f"evidence/transfer/{lp.seeds('B')[0]}-always.json"
    trial = decode_json(data[name])
    trial["rows"][0][2] = False
    data[name] = canonical_bytes(trial)
    _, table, _ = lp.training(ROOT, A)
    with pytest.raises(ValueError, match="terminal|incomplete"):
        lp.assess(data, "B", A, lp.fit(table))


def test_development_index_binds_exactly_the_observed_panel_seeds():
    from nisayon.engine.conditions import HISTORY_PATH, consumed_history

    entries = decode_json((panels.ROOT / HISTORY_PATH).read_bytes())["entries"]
    namespace = "panda-lift:" + lp.POLICY_SHA256
    consumed = consumed_history(panels.ROOT, namespace)
    for panel, pin in (
        ("A", A),
        ("B", "ba85fdcc504ab7ff1e9325cc78e104d1ee9808a85874c6a82055057139e723be"),
    ):
        frozen = panels.enrollment(panel)
        (entry,) = [
            e
            for e in entries
            if e["evidence"]["path"] == frozen.relative_to(panels.ROOT).as_posix()
        ]
        files, _ = lp.load(ROOT / (panel + ".nisayon.zip"), pin)
        assert files["evidence/frozen.json"] == frozen.read_bytes()
        assert (
            entry["namespace"] == namespace
            and entry["status"] == "assigned_development_all_spent_including_unused"
        )
        assert entry["evidence"]["sha256"] == file_digest(frozen)
        observed = sorted(
            decode_json(raw)["seed"] for name, raw in files.items() if name.endswith("-always.json")
        )
        assert observed == entry["seeds"] == sorted(lp.seeds(panel))
        assert set(observed) <= set(consumed["seeds"])
