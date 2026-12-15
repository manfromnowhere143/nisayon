"""Native boundary and failure controls. Run in the Brain 01 lock from the source root."""

import copy
import gzip
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
from ricci_brain.interfaces import observation_from_dict

from nisayon.engine.io import canonical_bytes, decode_json

from .branches import difference
from .session import PERIOD_NS, Release, Reset, Session
from .world import World


@pytest.fixture(scope="module")
def start():
    return Session(Reset("probe"))


@pytest.fixture
def opened(start):
    s = copy.deepcopy(start)
    s.step(Release(s.pin, 0, None))
    return s


@pytest.fixture(scope="module")
def sensor():
    with gzip.open(Path(__file__).with_name("evidence") / "nominal.inputs.json.gz") as stream:
        return observation_from_dict(decode_json(stream.read())["frames"][1]["observation"])


@pytest.mark.parametrize("arm", ["privileged", "fixed", "", False, None])
def test_no_privileged_arm(arm):
    with pytest.raises(ValueError):
        Reset("x", arm=arm)


@pytest.mark.parametrize("value", [True, -1, 2**64, 20e6, None, "0"])
def test_clock_release_is_atomic(opened, sensor, value):
    before = opened.pin
    with pytest.raises(ValueError):
        opened.step(Release(before, 1, sensor, value))
    assert opened.pin == before and not opened.closed


@pytest.mark.parametrize(
    "field,value",
    [
        ("tick", True),
        ("valid", (1, True, True, True)),
        ("delivered_s", 0.021),
        ("acquired_s", 0.022),
        ("gyro", (True, 0.0, 0.0)),
        ("gyro", (float("nan"), 0.0, 0.0)),
        ("foot_wrench", ()),
        ("joint_position", (0.0,) * 28),
        ("joint_velocity", [0.0] * 29),
        ("specific_force", None),
    ],
)
def test_reject_bad_observation(opened, sensor, field, value):
    before = opened.pin
    with pytest.raises(ValueError):
        opened.step(Release(before, 1, replace(sensor, **{field: value})))
    assert opened.pin == before


def test_wrong_reset_or_order(opened, sensor):
    other = Session(Reset("other"))
    for release in (
        Release(other.pin, 1, sensor),
        Release(opened.pin, True, sensor),
        Release(opened.pin, 2, sensor),
    ):
        with pytest.raises(ValueError):
            opened.step(release)
    issued = opened.step(Release(opened.pin, 1, sensor))
    assert issued["guard"]["mode"] == "accepted"
    with pytest.raises(ValueError):
        opened.step(Release(opened.pin, 2, sensor))
    with pytest.raises(ValueError):
        opened.step(Release(opened.pin, 2, replace(sensor, tick=100)))


def test_deadline_and_pending_are_distinct(opened, sensor):
    late = copy.deepcopy(opened)
    good = opened.step(Release(opened.pin, 1, sensor))
    missed = late.step(Release(late.pin, 1, sensor, PERIOD_NS + 1))
    assert good["proposal"] == missed["proposal"] and good["issued"] != missed["issued"]
    assert good["scheduled_this_interval"] == missed["scheduled_this_interval"]
    assert missed["guard"]["reasons"] == ["missed_deadline"]
    assert missed["measured_drive"] is None
    assert late.step(Release(late.pin, 2, None))["scheduled_this_interval"] == missed["issued"]


def test_terminal_refusal(opened):
    for i in (1, 2):
        result = opened.step(Release(opened.pin, i, None))
    assert result["guard"]["terminate_unqualified"] and not result["guard"]["safe_stop_established"]
    with pytest.raises(RuntimeError):
        opened.step(Release(opened.pin, 3, None))


def test_detached_outputs_replay_and_tamper(opened, sensor):
    d = opened.step(Release(opened.pin, 1, sensor))
    d["issued"]["torque_nm"][0] = 999
    d["estimate"]["contact_reliable"].clear()
    packet = opened.export()
    restored = Session.resume(packet, expected_pin=opened.pin)
    assert restored.state() == opened.state()
    assert restored.step(Release(restored.pin, 2, None)) == opened.step(
        Release(opened.pin, 2, None)
    )
    original = decode_json(packet)
    original["frames"][-1]["observation"]["gyro"][0] += 1
    with pytest.raises(ValueError):
        Session.resume(canonical_bytes(original), expected_pin=d["prefix_sha256"])
    with pytest.raises(ValueError):
        Session.resume(packet, expected_pin=opened.pin)
    with pytest.raises(ValueError):
        Session.resume(b'{"frames":[],"frames":[]}', expected_pin=opened.pin)


def test_exception_ends_session(opened, sensor, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("interrupted")

    monkeypatch.setattr(opened._policy, "step", fail)
    with pytest.raises(RuntimeError, match="interrupted"):
        opened.step(Release(opened.pin, 1, sensor))
    assert opened.closed


def test_fork_isolation_restore_and_future():
    parent = World("nominal").advance(4)
    original = parent.checkpoint()
    fork = parent.fork()
    assert fork._model is not parent._model and fork._data.model is fork._model
    assert not np.shares_memory(fork._session._policy.filter.P, parent._session._policy.filter.P)
    fork.step(validation_ns=PERIOD_NS + 1)
    assert parent.checkpoint() == original
    checkpoint = fork.checkpoint()
    restored = World.restore(checkpoint, expected_sha256=sha256(checkpoint).hexdigest())
    assert restored.advance(8).timeline == fork.advance(8).timeline
    delta = difference(parent.advance(8).timeline, fork.timeline, 4)
    assert (delta["issued"], delta["drive"], delta["observation"]) == (4, 5, 6)
    with pytest.raises(ValueError):
        difference(parent.timeline, fork.timeline, 5)
    with pytest.raises(ValueError):
        difference(parent.timeline, fork.timeline, 8)
    with pytest.raises(ValueError):
        restored.outcome()


def test_checkpoint_needs_more_than_a_checksum():
    world = World("compound").advance(4)
    checkpoint = world.checkpoint()
    damaged = decode_json(checkpoint)
    damaged["queue"] = "0" * 64
    data = canonical_bytes(damaged)
    with pytest.raises(ValueError, match="digest"):
        World.restore(data, expected_sha256=sha256(checkpoint).hexdigest())
    with pytest.raises(ValueError, match="boundary"):
        World.restore(data, expected_sha256=sha256(data).hexdigest())
    for value in (-1, True, 651):
        with pytest.raises(ValueError):
            world.advance(value)


def test_no_advance_past_refusal():
    world = World("nominal")
    for _ in range(3):
        world.step(validation_ns=PERIOD_NS + 1)
    assert world.ended and world.outcome()["censored"]
    with pytest.raises(RuntimeError):
        world.step()
    with pytest.raises(RuntimeError):
        world.fork()
