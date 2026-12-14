"""Adverse controls use authored signals, separate from the retained G1 results."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from nisayon.engine import contact_transition as api
from nisayon.engine.contact_review import ADAPTER, BRAIN, replay, review
from nisayon.engine.contact_rules import ROOT, assess
from nisayon.engine.declarations import DeclarationConflict
from nisayon.engine.io import canonical_bytes, digest
from nisayon.qualification.bundle import _pack, _read_bundle, _sha

DEV = [{"seed": 11, "mass_g": 150}]
FINAL = [{"seed": 47, "mass_g": 180}]
NEW = dict(ROOT, mu_milli=500, cone_milli=350, lift_mm=70)


class Signals:
    @staticmethod
    def bindings():
        return dict(
            adapter=ADAPTER,
            brain=BRAIN,
            platform="authored fixture",
            python="3.12.13",
            mujoco="3.3.2",
            numpy="1.26.4",
            osqp="1.0.4",
            scipy="1.13.1",
        )

    @staticmethod
    def acquire(slot):
        config = slot["recipe"]
        mu = config["mu_milli"] / 1000
        rows = []
        for i in range(801):
            lift = 50 <= i < 150
            hand = config["park_mm"] if 715 <= i <= 725 else 30
            row = [
                i * 0.02,
                0.75,
                0.8 + (config["lift_mm"] - 10) / 1000 * lift,
                0.0,
                not lift,
                i < 500,
                i < 500,
                0.1 if i > 250 else 0.0,
                0.04 if i == 200 else 0.0,
                0.0,
                0.0,
                0.07,
                0.0,
                0.0,
                0.0,
                False,
                0.8 + hand / 1000,
                0.8 + hand / 1000,
                mu,
                mu,
            ]
            rows.append(row)
        return {
            "binding": digest(slot),
            "soles": [mu] * 8,
            "plane": 0.8,
            "rows": rows,
            "end": "horizon",
            "hashes": dict.fromkeys(
                (
                    "initial",
                    "states",
                    "actions",
                    "reset_to_task",
                    "task_to_park",
                    "park_to_inspect",
                ),
                digest(rows),
            ),
            "cost": dict(
                setup_ns=1,
                task_ns=2,
                park_ns=3,
                inspect_ns=4,
                cpu_ns=10,
                total_ns=10,
                guard_ticks=0,
                host_misses=0,
                terminal_repeats=0,
            ),
            "native_task": True,
        }


def enroll(path, role, candidate, mode="ready"):
    state = api.inspect(path)
    previous = state["accepted_development"]
    return api.enroll(
        path,
        role,
        candidate,
        expected_checkpoint=state["checkpoint"],
        expected_parent=previous and previous["receipt"],
        commission=mode,
    )


def resume(path, producer=Signals, limit=None):
    state = api.inspect(path)
    return api.resume(
        path,
        producer,
        enrollment=state["enrollment"],
        expected_checkpoint=state["checkpoint"],
        max_trials=limit,
    )


def stage(path, role, config, mode="ready", producer=Signals):
    enroll(path, role, config, mode)
    return resume(path, producer)


@pytest.fixture
def store(tmp_path):
    root = tmp_path / "store"
    api.create(root, Signals, development=DEV, terminal=FINAL)
    stage(root, "root", ROOT)
    return root


def test_do_not_interpret_contact_as_slider():
    from nisayon.engine.succession_review import policy

    with pytest.raises(ValueError):
        policy(ROOT)


def test_preserve_lineage_and_distinguish_last_acquisition(store, tmp_path):
    first = stage(store, "change", NEW)
    assert first["accepted_development"]["recipe"] == NEW
    adverse = dict(NEW, mu_milli=400, lift_mm=80, park_mm=20)
    failed = stage(store, "change", adverse)
    assert failed["accepted_development"] == first["accepted_development"]
    assert failed["last_observation"]["recipe"] == adverse
    assert failed["stages"][-1]["parent"] == first["accepted_development"]["receipt"]
    assert failed["stages"][-1]["gain_m"][0] > 0.005
    assert failed["stages"][-1]["cells"][-1]["metrics"]["violations"] == {"park": 715}
    interrupted = stage(store, "change", dict(NEW, mu_milli=350), "interrupted")
    assert interrupted["last_observation"]["possible_mu_milli"] == [350, 400, 500]
    assert interrupted["stages"][-1]["outcome"] == "unresolved"
    assert interrupted["hardware"] == "unobserved"
    assert interrupted["accepted_development"] == first["accepted_development"]
    final = stage(store, "confirm", NEW)
    assert final["confirmation"] == "supported"
    last = final["stages"][-1]
    assert [c["cell"] for c in last["cells"]] == ["original", "parent", "joint"]
    assert all(c["condition"] == FINAL[0] for c in last["cells"])
    assert last["against"] == ROOT
    with pytest.raises(ValueError, match="closed"):
        enroll(store, "change", adverse)
    output = tmp_path / "review.nisayon.zip"
    pin = api.export(store, output, expected_checkpoint=final["checkpoint"])
    assert review(output, expected_checkpoint=pin["checkpoint"]) == final
    with pytest.raises(ValueError, match="checkpoint"):
        review(output, expected_checkpoint=first["checkpoint"])
    with pytest.raises(FileExistsError):
        api.export(store, output, expected_checkpoint=final["checkpoint"])


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("slow", "rejected"),
        ("missing_datum", "unresolved"),
        ("lost_carrier", "unresolved"),
        ("changed_mapping", "invalid"),
        ("interrupted", "unresolved"),
    ],
)
def test_commission_and_support(store, mode, expected):
    result = stage(store, "change", NEW, mode)
    assert result["accepted_development"]["recipe"] == ROOT
    assert result["stages"][-1]["outcome"] == expected
    if mode == "slow":
        assert result["last_observation"]["service"] == "supported"
        assert result["stages"][-1]["reason"] == "support_exhausted"
    else:
        assert len(result["completed"]) == 1


def test_reference_failure_on_new_contact_does_not_veto_repair(store):
    class Repair(Signals):
        @staticmethod
        def acquire(slot):
            t = Signals.acquire(slot)
            if slot["cell"] == "material_only":
                t["rows"][180][11] = 0.3
                t["native_task"] = False
            return t

    state = stage(store, "change", NEW, producer=Repair)
    assert state["stages"][-1]["cells"][1]["metrics"]["outcome"] == "rejected"
    assert state["stages"][-1]["outcome"] == "supported"


def test_missing_suffix_and_guard_are_not_labeled_falls(store):
    class Loss(Signals):
        @staticmethod
        def acquire(slot):
            t = Signals.acquire(slot)
            if slot["cell"] == "joint":
                t.update(rows=t["rows"][:334], end="guard", native_task=False)
                t["cost"].update(guard_ticks=3, terminal_repeats=3)
            return t

    state = stage(store, "change", NEW, producer=Loss)
    assert state["stages"][-1]["outcome"] == "unresolved"
    assert state["last_observation"]["tick"] == 333


def test_one_retry_not_a_new_condition(store):
    class Lost(Signals):
        @staticmethod
        def acquire(slot):
            raise KeyboardInterrupt

    enrolled = enroll(store, "change", NEW)
    partial = resume(store, limit=3)
    assert len(partial["remaining"]) == 1
    for _ in range(2):
        with pytest.raises(KeyboardInterrupt):
            resume(store, Lost)
        assert api.inspect(store)["last_observation"]["status"] == "unknown_after_start"
    state = resume(store)
    assert state["stages"][-1]["outcome"] == "unresolved"
    assert len(state["interrupted"]) == 2
    assert [i["try"] for i in state["interrupted"]] == [0, 1]
    assert all(x["enrollment"] == enrolled["enrollment"] for x in state["interrupted"])
    assert len(state["completed"]) == 4


@pytest.mark.parametrize("fault", ["capture", "source", "omission"])
def test_failures_do_not_buy_a_new_attempt(store, fault):
    class Failed(Signals):
        @staticmethod
        def acquire(slot):
            if fault == "capture":
                raise RuntimeError("acquisition error")
            if fault == "source":
                Failed.bindings = lambda: dict(Signals.bindings(), osqp="new")
            t = Signals.acquire(slot)
            del t["rows"][5]
            return t

    enroll(store, "change", NEW)
    with pytest.raises((RuntimeError, ValueError)):
        resume(store, Failed)
    state = resume(store)
    assert state["stages"][-1]["outcome"] == "invalid"
    assert len(state["completed"]) == 4 and not state["interrupted"]


def test_live_change_is_fresh_after_an_identical_screen(store):
    old = stage(store, "screen", NEW)
    first = stage(store, "screen", NEW)
    assert len(first["completed"]) == len(old["completed"]) == 4
    assert first["accepted_development"] == old["accepted_development"]
    state = stage(store, "change", NEW)
    assert len(state["completed"]) == 8
    assert state["stages"][-1]["cells"][-1]["source"] != first["stages"][-1]["cells"][-1]["source"]
    with pytest.raises(DeclarationConflict):
        api.enroll(
            store,
            "confirm",
            NEW,
            expected_parent=old["accepted_development"]["receipt"],
            expected_checkpoint=state["checkpoint"],
        )


def test_two_processes_cannot_enroll_the_same_head(store):
    state = api.inspect(store)
    command = [
        sys.executable,
        "-c",
        f"""
from nisayon.engine.contact_transition import enroll,DeclarationConflict
try:
    enroll({str(store)!r},"change",{NEW!r},expected_parent={state["accepted_development"]["receipt"]!r},
           expected_checkpoint={state["checkpoint"]!r})
except DeclarationConflict:
    raise SystemExit(3)
""",
    ]
    children = [subprocess.Popen(command) for _ in range(2)]
    assert sorted(p.wait(timeout=45) for p in children) == [0, 3]
    assert resume(store)["accepted_development"]["recipe"] == NEW


def test_refuse_omission_and_forged_promotion(store, tmp_path):
    from nisayon.engine.contact_review import BUNDLE

    state = stage(store, "change", NEW, "interrupted")
    path = tmp_path / "out.zip"
    api.export(store, path, expected_checkpoint=state["checkpoint"])
    index, payload, _ = _read_bundle(path, schema=BUNDLE, identity_field="campaign_sha256")
    key = sorted(payload)[-1]
    receipt = json.loads(payload[key])
    receipt["data"]["promoted"] = True
    payload[key] = canonical_bytes(receipt) + b"\n"
    index["files"][key] = {"sha256": _sha(payload[key]), "bytes": len(payload[key])}
    path.write_bytes(_pack({**payload, "bundle.json": canonical_bytes(index) + b"\n"}))
    with pytest.raises(ValueError, match="decision"):
        review(path, expected_checkpoint=digest(receipt))
    raw = {p.name: p.read_bytes() for p in (Path(store) / "receipts").glob("*.json")}
    del raw["0004.json"]
    with pytest.raises(ValueError, match="missing"):
        replay(raw)


@pytest.mark.parametrize(
    "mutation",
    ["time", "mu", "command", "plant", "head", "old", "claim", "mapping", "order", "memory"],
)
def test_no_relabeling(store, mutation):
    enroll(store, "change", NEW)
    resume(store, limit=2)
    files = {p.name: p.read_bytes() for p in (store / "receipts").glob("*.json")}
    receipts = [json.loads(files[k]) for k in sorted(files)]
    root = receipts[0]["plan"]
    result = receipts[-1]["data"]
    if mutation == "time":
        result["rows"][500][0] += 0.1
    elif mutation == "mu":
        result["rows"][500][19] = 0.6
    elif mutation == "command":
        receipts[5]["data"]["candidate"]["lift_mm"] += 1
    elif mutation == "plant":
        result["soles"][2] = 0.6
    elif mutation == "head":
        receipts[5]["data"]["parent"] = "f" * 64
    elif mutation == "old":
        receipts[-1]["data"] = receipts[3]["data"]
    elif mutation == "claim":
        root["rule"]["park"] = "skip"
    elif mutation == "mapping":
        receipts[5]["data"]["commission"]["mapping"] = "new"
    elif mutation == "order":
        root["terminal"][:] = DEV
    else:
        del result["hashes"]["initial"]
    with pytest.raises(ValueError):
        replay({f"{i:04}.json": canonical_bytes(v) + b"\n" for i, v in enumerate(receipts)})


def test_recompute_from_primitives_not_votes():
    slot = {"recipe": ROOT}
    trace = Signals.acquire(slot)
    trace["rows"][200][8] = 0.0
    with pytest.raises(ValueError, match="original task"):
        assess(trace, slot)
    trace["native_task"] = False
    assert assess(trace, slot)["violations"] == {"clearance": 650}
