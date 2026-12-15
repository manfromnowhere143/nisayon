"""One isolated local worker. The transport owns the waits, outside the policy."""

import os
import select
import socket
import sys
from time import monotonic_ns as clock
from time import process_time_ns, thread_time_ns

from ricci_brain import model
from ricci_brain.control import smooth
from ricci_brain.interfaces import observation_from_dict

from examples.qualification.actuator_receipt.receiver import read, send
from examples.qualification.contact_transition import native
from experiments.ricci_research.session import _check_packet
from nisayon.engine.contact_rules import ROOT, pin, require, same
from nisayon.engine.io import digest

from .contract import PERIOD, WAIT, job_key, vector


def wait_until(target):
    while (remaining := target - clock()) > 0:
        select.select([], [], [], remaining / 1e9)


class Controller:
    """Use the original service adapter with the Brain 01 candidate arm."""

    def __init__(self):
        reference, _ = model.load_robot()
        self.policy = native._policy(reference, ROOT)
        self.policy.arm = "candidate"
        self.initial = self.policy.supervisor.last.tolist()
        self.last = None

    def solve(self, tick, observation, last, repeats):
        now = tick * 0.020
        obs = None if observation is None else observation_from_dict(observation.copy())
        _check_packet(obs, now, self.last)
        policy = self.policy
        policy.supervisor.last[:] = vector(last)
        policy.supervisor.repeats = repeats
        park = ROOT["park_mm"] / 1000
        policy.controller.offset = park * smooth(now, 13, 14) + (0.03 - park) * smooth(
            now, 14.5, 15.5
        )
        command, _ = policy.step(obs, tick, now, modeled_elapsed_s=PERIOD / 1e9)
        self.last = obs
        return {
            "torque": [float(x) for x in command.torque_nm],
            "accept": command.disposition == "accepted",
            "release": command.release_fixture,
        }


def serve(stream):
    epoch = pin(read(stream))
    controller = Controller()
    send(stream, {"pid": os.getpid(), "epoch": epoch, "initial": controller.initial})
    previous, count = -1, 0
    while (job := read(stream)) is not None:
        key = job_key(job)
        tick = job["tick"]
        require(job["epoch"] == epoch and type(tick) is int and tick > previous, "bad job order")
        previous = tick
        count += 1
        entry = clock()
        cpu = thread_time_ns()
        command = controller.solve(tick, job["observation"], job["last"], job["repeats"])
        cpu = thread_time_ns() - cpu
        returned = clock()
        if job["hold"] == "before":
            wait_until(job["target"] + WAIT)
        message = {
            "tick": tick,
            "key": key,
            **command,
            "entry": entry,
            "returned": returned,
            "cpu": cpu,
            "sent": clock(),
        }
        send(stream, message)
        same(read(stream), digest(message), "acknowledgment mismatch")
        ack = clock()
        if job["hold"] == "after":
            wait_until(job["target"] + WAIT)
        send(stream, {"key": key, "ack": ack, "free": clock()})
    send(stream, {"jobs": count, "cpu": process_time_ns()})


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as link:
        link.settimeout(10)
        with link.makefile("rwb") as stream:
            serve(stream)
