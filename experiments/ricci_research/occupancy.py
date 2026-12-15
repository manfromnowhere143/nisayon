"""Controlled change to worker availability after a verified G1 prefix."""

import argparse
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from ricci_brain.interfaces import Command

from nisayon.engine import command_delivery
from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest, write_json

from .recovery import WINDOW
from .review import INDEX_SHA256, load
from .session import PERIOD_NS, _check_packet
from .world import World


def sources():
    return {
        "index": INDEX_SHA256,
        "adapter": file_digest(Path(__file__)),
        "clock": file_digest(Path(command_delivery.__file__)),
        "plan": file_digest(Path(__file__).with_name("OCCUPANCY.md")),
    }


class _SingleWorker:
    """Takes ownership of a disposable fork. Never export this suffix as Session inputs."""

    def __init__(self, session):
        if session.closed or len(session._inputs) != WINDOW[0]:
            raise ValueError("wrong worker boundary")
        self.clock = command_delivery.CommandClock(PERIOD_NS, WINDOW[0])
        self.pin = session.pin
        self.pending = session._pending
        self.last = session._last
        self.policy = session._policy
        self.events = []

    def step(self, release):
        tick, obs = release.tick, release.observation
        if self.pin != release.previous_sha256:
            raise ValueError("wrong worker prefix")
        now = tick * 0.020
        _check_packet(obs, now, self.last)
        duration = release.modeled_validation_ns if self.clock.available else None
        state, self.clock = self.clock.advance(tick, duration)
        guard = self.policy.supervisor
        if state == "busy":
            # This is a guard-only call. Never advance estimator, solver or task time.
            torque, admission = guard.admit(guard.last, obs, now, (PERIOD_NS + 1) / 1e9, False)
            issued = Command(tick, tuple(torque), False, admission["mode"])
            proposal = None
        else:
            issued, meta = self.policy.step(obs, tick, now, modeled_elapsed_s=duration / 1e9)
            proposal, admission = guard.proposal, meta["guard"]
        admitted = admission["mode"] == "accepted"
        if state != "ready" and (admitted or issued.release_fixture):
            raise ValueError("unavailable output escaped")
        event = {
            "tick": tick,
            "state": state,
            "duration_ns": duration,
            "source": tick if admitted else None,
            "sensor": None if obs is None else obs.tick,
            "worker_sensor": self.policy.last_tick,
            "refusals": guard.supervisor.repeats,
        }
        self.events.append(event)
        result = {
            "proposal": proposal,
            "issued": asdict(issued),
            "scheduled_this_interval": asdict(self.pending),
            "guard": admission,
        }
        self.pin = digest(
            {
                "previous": self.pin,
                "event": event,
                "result": result,
                "packet": None if obs is None else asdict(obs),
            }
        )
        self.pending = issued
        if obs is not None:
            self.last = obs
        return result


def _execute(world, slots):
    # Only the local worker changes. World still owns all sensing and integration.
    worker = _SingleWorker(world._session)
    world._session = worker
    while not world.ended:
        world.step(validation_ns=PERIOD_NS if world.tick in slots else None)
    timeline = world.timeline
    return {
        "reserved": slots,
        "events": worker.events,
        "outcome": world.outcome(),
        "motion_sha256": digest([r["physics"] for r in timeline]),
        "timeline_sha256": digest(timeline),
        "releases": world.tick,
    }


def run(directory):
    directory.mkdir(parents=True, exist_ok=False)
    started = perf_counter()
    identity = sources()
    reference = decode_json(load()["recovery.json"])
    root = World("deadline").advance(WINDOW[0])
    boundary = root.checkpoint()
    if sha256(boundary).hexdigest() != reference["boundary_sha256"]:
        raise ValueError("prefix mismatch")
    setup = perf_counter() - started
    rows, changes, successes = [], [], []
    with (directory / "attempts.jsonl").open("xb") as log:
        for old in [*reference["assignments"], reference["all_timely"]]:
            t0 = perf_counter()
            row = _execute(root.fork(), old["timely"])
            if root.checkpoint() != boundary:
                raise ValueError("parent changed")
            record = {"wall_s": perf_counter() - t0, **row}
            log.write(canonical_bytes(record) + b"\n")
            log.flush()
            rows.append(record)
            if row["outcome"]["completed"]:
                if len(row["reserved"]) == 2:
                    successes.append(row)
            elif old["outcome"]["completed"]:
                changes.append(row)
            print(row["reserved"], row["releases"], row["outcome"]["outcome"], flush=True)
    if any(rows[-1][k] != reference["all_timely"][k] for k in ("motion_sha256", "outcome")):
        raise ValueError("all-timely control diverged")
    search = perf_counter() - started - setup
    repeats = []
    for expected in successes[:1] + changes[:1]:
        t0 = perf_counter()
        fresh = World("deadline").advance(WINDOW[0])
        if fresh.checkpoint() != boundary or _execute(fresh, expected["reserved"]) != expected:
            raise ValueError("fresh continuation mismatch")
        repeats.append(
            {
                "reserved": expected["reserved"],
                "timeline_sha256": expected["timeline_sha256"],
                "wall_s": perf_counter() - t0,
            }
        )
    if identity != sources():
        raise ValueError("sources changed")
    result = {
        "sources": identity,
        "boundary_sha256": reference["boundary_sha256"],
        "prefix_s": setup,
        "search_and_control_s": search,
        "rows": rows,
        "fresh": repeats,
        "total_s": perf_counter() - started,
    }
    write_json(directory / "occupancy.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    run(parser.parse_args().destination)
