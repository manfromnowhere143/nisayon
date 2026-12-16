"""Keep the N127 control loop. Change only locally scoped wait and observation probes."""

import json
import os
import threading
from collections import deque
from contextlib import ExitStack
from time import monotonic_ns, sleep
from unittest.mock import patch

from nisayon.engine.contact_rules import same

from ..ricci_receiver import live
from ..ricci_timing.worker import wait_until
from ..ricci_warning import runtime
from .trace import LANES, Buffer


def single(target):
    left = target - monotonic_ns()
    if left > 0:
        sleep(0.75 * left / 1e9)
        wait_until(target)


class Wait:
    """Mirror the staged wait at release and close. One extra return barrier on the loop only."""

    def __init__(self, buffer, spec):
        self.loop = buffer
        self.spec = spec
        self.call = 0

    def __call__(self, target):
        j, end = divmod(self.call, 2)
        self.call += 1
        mark = self.loop.mark
        mark(j, "edge_in" if end else "release_in", target)
        steps = 1 if end and self.spec["mode"] == "short" else 2
        for i in range(steps):
            left = target - monotonic_ns()
            if left <= 0:
                break
            mark(j, "sleep_in", left)
            sleep(0.75 * left / 1e9)
            mark(j, "sleep_out", i)
        else:
            mark(j, "final_in", target)
            wait_until(target)
            mark(j, "final_out")
        if end and j == self.spec["focus"] and self.spec["challenge"] == "wait":
            barrier(self.loop, j, target + 22_000_000)
        mark(j, "edge_out" if end else "release_out")


def barrier(loop, j, target):
    loop.mark(j, "hold_in", target)
    wait_until(target)
    loop.mark(j, "hold_out", target)


def instrument_plant(plant, buffer, spec, targets):
    """The sample used at j+1 is drawn at substep 8 of j. No read-ahead by the controller."""
    capture = plant.stream.capture
    advance = plant.advance
    observe = plant.observation
    selected = spec["focus"]
    name = spec["challenge"]
    mark = buffer.mark

    def draw(m, sensor, tick, t):
        j, sub = divmod(tick, 10)
        if sub != 8:
            return capture(m, sensor, tick, t)
        if j == selected and name == "before":
            barrier(buffer, j, targets[j] + 42_000_000)
        mark(j, "capture_in", tick)
        packet = capture(m, sensor, tick, t)
        mark(j, "captured", tick)
        return packet

    class Queue(deque):
        def append(self, item):
            super().append(item)
            if item.tick % 10 == 8:
                j = item.tick // 10
                mark(j, "queued", item.tick)
                if j == selected and name == "after":
                    barrier(buffer, j, targets[j] + 42_000_000)

    def step(j):
        mark(j, "integration_in")
        motion = advance(j)
        mark(j, "integration_out")
        return motion

    def observation(j):
        mark(j, "delivery_in")
        packet = observe(j)
        mark(j, "delivered", packet["tick"] if packet else -1)
        return packet

    plant.queue = Queue(plant.queue)
    plant.stream.capture = draw
    plant.advance = step
    plant.observation = observation
    return plant


class ObservedLock:
    def __init__(self, j, actors):
        self.j = j
        self.actors = actors
        self.role = threading.local()
        self.inner = threading.Lock()

    def __enter__(self):
        lane = self.role.buffer
        lane.mark(self.j, "request")
        self.inner.acquire()
        lane.mark(self.j, "acquired")

    def __exit__(self, *exc):
        self.inner.release()
        self.role.buffer.mark(self.j, "unlocked")


def instrument_port(actors, targets):
    class Watch(live.Port):
        def __init__(self, tick, target, key):
            super().__init__(tick, target, key, now=self.bound)
            self.lock = ObservedLock(tick, actors)
            targets.append(target)

        def bound(self):
            t = monotonic_ns()
            self.lock.role.buffer.mark(self.tick, "stamp", t)
            return t

        def offer(self, key, kind, torque, release=False):
            self.lock.role.buffer = actors[kind]
            return super().offer(key, kind, torque, release)

        def close(self):
            self.lock.role.buffer = actors["loop"]
            v = super().close()
            actors["loop"].mark(self.tick, "closed")
            return v

    return Watch


def measure(spec, clock):
    if spec["mode"] == "off":
        return live.measure(spec)
    if spec["mode"] == "light":
        calls = 0

        def wait(target):
            nonlocal calls
            calls += 1
            (live.staged if calls % 2 else single)(target)

        return runtime.local(live.measure, staged=wait)(spec)

    actors = {role: Buffer(clock) for role in LANES}
    children = []
    targets = []
    popen = live.Popen

    def start(command, **kw):
        r, w = os.pipe()
        with os.fdopen(r, "rb") as source:
            kw["pass_fds"] = (*kw["pass_fds"], w)
            try:
                proc = popen(
                    [*command[:2], "experiments.ricci_schedule.trace", str(w), *command[2:]], **kw
                )
            finally:
                os.close(w)
            children.append(json.load(source))
        return proc

    def plant(s, last):
        return instrument_plant(live.plant_for(s, last), actors["loop"], s, targets)

    def deliver(s, port, packet, *rest):
        if s["mode"] == "earlier" and port.tick == s["focus"]:
            wait_until(packet["target"] + 15_000_000)
        return live.deliver(s, port, packet, *rest)

    run = runtime.local(
        live.measure,
        staged=Wait(actors["loop"], spec),
        Port=instrument_port(actors, targets),
        plant_for=plant,
        deliver=deliver,
    )
    with ExitStack() as scope:
        # This isolated acquisition process owns both child launches. No system-wide changes.
        for module in (live, runtime):
            scope.enter_context(patch.object(module, "Popen", start))
        packet = run(spec)
    same(
        [c["pid"] for c in children], [packet["driver_pid"], packet["processes"][1]], "child clocks"
    )
    packet["observer"] = dict(children=children, lanes={k: b.export() for k, b in actors.items()})
    return packet
