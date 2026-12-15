"""Check a real worker veto against the versioned, observation-only shadow decision."""

import gzip
from dataclasses import asdict, replace
from pathlib import Path

from ricci_brain.interfaces import observation_from_dict

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import decode_json, file_digest

from ..ricci_research.session import Release, Reset, Session
from ..ricci_timing.contract import PERIOD, backup, decision
from ..ricci_timing.worker import Controller
from .eligibility import SHADOW, Window, qualify_backup, qualify_proposal

TRACE = "09f0f99bd9ca88eadee2ccc75b9d95d8e13b7ac5f0aa3c46d964367051a2bd74"


def probe(sample, value):
    obs = replace(
        sample, valid=(True, False, True, True), joint_velocity=(value, *sample.joint_velocity[1:])
    )
    run = Session(Reset("n126-encoder"))
    run.step(Release(run.pin, 0, None))
    step = run.step(Release(run.pin, 1, obs))
    copy = Session.resume(run.export(), expected_pin=run.pin)
    later = copy.step(Release(copy.pin, 2, None))
    same(step["issued"], later["scheduled_this_interval"], "different pending command")
    require(
        step["estimate"] is None and "missing_sensor" in step["guard"]["reasons"], "sensor accepted"
    )
    worker = Controller()
    worker.solve(0, None, worker.initial, 0)
    reply = worker.solve(1, asdict(obs), worker.initial, 1)
    legacy = backup(worker.initial, list(obs.joint_velocity))
    same(decision(reply, legacy), decision(None, legacy), "veto and absent reply differ")
    same(step["issued"]["torque_nm"], legacy, "different historical fallback")
    # Give the candidate every timing advantage. An invalid channel alone must suffice.
    window = Window(PERIOD, 2 * PERIOD, 2 * PERIOD)
    candidate = qualify_backup(worker.initial, obs.joint_velocity, obs, PERIOD, window)
    for slot in (None, dict(reply=reply, validated=window.edge_ns)):
        primary = qualify_proposal(slot, obs, PERIOD, window.edge_ns)
        require(not primary.eligible and primary.torque_nm is None, "unqualified worker return")
    require(
        candidate.reason == "invalid_encoders" and candidate.torque_nm is None, "invalid damping"
    )
    return dict(
        placeholder_rad_s=value,
        legacy_nm=legacy[0],
        guard=step["guard"]["reasons"],
        shadow=asdict(candidate),
    )


def check():
    path = Path(__file__).parents[1] / "ricci_research/evidence/nominal.inputs.json.gz"
    same(file_digest(path), TRACE, "different sensor source")
    with gzip.open(path) as stream:
        sample = observation_from_dict(decode_json(stream.read())["frames"][1]["observation"])
    require(all(sample.valid), "invalid source")
    rows = [probe(sample, v) for v in (0.0, 1.0)]
    same(rows[0]["shadow"], rows[1]["shadow"], "invalid payload affected the shadow")
    same(rows[0]["legacy_nm"] - rows[1]["legacy_nm"], 1.5, "changed reference")
    return dict(version=SHADOW, trace=TRACE, rows=rows)


if __name__ == "__main__":
    import json

    print(json.dumps(check(), indent=2))
